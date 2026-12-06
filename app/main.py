from fastapi import FastAPI, HTTPException, Request
import logging

from models.email_models import EmailVerificationRequest, EmailVerificationResult 
from services.email_verifier_service import EmailVerifierService 
from database import db
import traceback
from services.DNS_data_parse import get_mx_records, get_ip_address, get_company_name

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(title="Email Verification API")

@app.middleware("http")
async def log_requests(request: Request, call_next):
    response = await call_next(request)
    logger.info(f"Request: {request.method} {request.url}")
    return response

@app.post("/verify-email")
async def verify_email(request: EmailVerificationRequest):
    try:
        email = request.email
        # Create verifier service instance
        verifier = EmailVerifierService()
        
        # Get verification result
        verification_result = await verifier.verify_email(email)

        # Create verification result object
        email_verification = EmailVerificationResult(
            email=email,
            is_valid_syntax=verification_result.is_valid_syntax,
            is_valid_domain=verification_result.is_valid_domain,
            has_mx_record=verification_result.has_mx_record,
            is_disposable=verification_result.is_disposable,
            verification_date=verification_result.verification_date,
            mx_details=verification_result.mx_details
        )
      
        return {
            "verification_result": verification_result,
            "email": email_verification
        }
    except Exception as e:
        logger.error(f"Error verifying email: {e}\n{traceback.format_exc()}")
        #add error for invalid email syntax 
        if "Invalid email syntax" in str(e):
            raise HTTPException(status_code=400, detail="Invalid email syntax")
        #add error for invalid domain
        if "Invalid domain" in str(e):
            raise HTTPException(status_code=400, detail="Invalid domain")
        
        raise HTTPException(status_code=500, detail="Internal Server Error")

@app.get("/verification-history/{email}")
async def get_verification_history(email: str):
    """
    Retrieve the verification history for a specific email.
    """
    logger.info(f"Received request to get verification history for email: {email}")
    try:
        # Create verifier service instance
        verifier = EmailVerifierService()
        result = await verifier.db_manager.get_verification_history(email)
        
        if result:
            logger.info(f"Verification history found: {result}")
            return result
        logger.info("No verification history found")
        return {"message": "No verification history found"}
    except Exception as e:
        logger.error(f"Error retrieving verification history: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/dns-lookup/{domain}")
async def dns_lookup(domain: str):
    """
    Retrieve MX records, IP addresses, and company names for a given domain.
    """
    logger.info(f"Received request to perform DNS lookup for domain: {domain}")
    try:
        mx_records = get_mx_records(domain)
        if isinstance(mx_records, str):
            raise HTTPException(status_code=400, detail=mx_records)
        
        results = []
        for mail_server, preference in mx_records:
            ip_address = get_ip_address(mail_server)
            if "Invalid" in ip_address:
                results.append({"mail_server": mail_server, "error": ip_address})
                continue
            
            company_name = get_company_name(ip_address)
            results.append({
                "mail_server": mail_server,
                "ip_address": ip_address,
                "company_name": company_name
            })
        
        return results
    except Exception as e:
        logger.error(f"Error performing DNS lookup: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    logger.info("Health check endpoint called")
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
