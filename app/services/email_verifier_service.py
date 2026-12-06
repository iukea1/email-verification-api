import re
import dns.resolver
import socket
import asyncio
from datetime import datetime
from typing import Dict, Any, List, Union
from database.db import DatabaseManager
from models.email_models import EmailVerificationResult
import logging
import traceback
import whois

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Create a file handler
file_handler = logging.FileHandler('email_verifier_service.log')
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))  # Corrected logging format specifier
logger.addHandler(file_handler)

class EmailVerifierService:
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.disposable_domains = frozenset(self._load_disposable_domains())  # frozenset for optimized lookups

    @staticmethod
    def _load_disposable_domains() -> set:
        """Load disposable email domains from a predefined list."""
        return {
            'tempmail.com',
            'guerrillamail.com',
            'temp-mail.org',
            'throwawaymail.com',
            '10minutemail.com',
            'mailinator.com'
        }

    def validate_syntax(self, email: str) -> bool:
        """Validate email syntax using regex pattern."""
        logger.info(f"Validating syntax for email: {email}")
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        is_valid = bool(re.match(pattern, email))
        logger.info(f"Syntax validation result for {email}: {is_valid}")
        return is_valid

    async def verify_domain(self, domain: str) -> bool:
        """Verify if domain exists and is reachable."""
        logger.info(f"Verifying domain: {domain}")
        try:
            await asyncio.get_event_loop().getaddrinfo(domain, None)
            logger.info(f"Domain {domain} is reachable")
            return True
        except socket.gaierror as e:
            logger.error(f"Error verifying domain {domain}: {e}\n{traceback.format_exc()}")
            return False

    async def check_mx_records(self, domain: str) -> bool:
        """Check if domain has valid MX records."""
        logger.info(f"Checking MX records for domain: {domain}")
        try:
            resolver = dns.resolver.Resolver()
            mx_records = resolver.resolve(domain, 'MX')
            has_mx = len(mx_records) > 0
            logger.info(f"MX records check result for {domain}: {has_mx}")
            return has_mx
        except dns.resolver.NXDOMAIN:
            logger.error(f"Domain {domain} does not exist (NXDOMAIN).")
            return False
        except (dns.resolver.NoAnswer, dns.resolver.NoNameservers, dns.exception.Timeout) as e:
            logger.error(f"MX check error for {domain}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error checking MX records for domain {domain}: {e}\n{traceback.format_exc()}")
            return False

    def is_disposable(self, email: str) -> bool:
        """Check if email domain is disposable."""
        try:
            domain = email.split('@')[1].lower()
        except IndexError:
            logger.error("Email does not contain a domain part.")
            return False
        is_disposable = domain in self.disposable_domains
        logger.info(f"Disposable check result for {email}: {is_disposable}")
        return is_disposable

    def get_mx_records(self, domain: str) -> Union[List[Dict[str, Union[str, int]]], str]:
        """Retrieve MX records for a domain."""
        try:
            answers = dns.resolver.resolve(domain, 'MX')
            return [{"mail_server": rdata.exchange.to_text(), "preference": rdata.preference} for rdata in answers]
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.resolver.NoNameservers) as e:
            logger.warning(f"Failed to retrieve MX records for {domain}: {e}")
            return str(e)
        except Exception as e:
            logger.error(f"Unexpected error retrieving MX records for {domain}: {e}\n{traceback.format_exc()}")
            return f"An error occurred: {e}"

    def get_ip_address(self, mail_server: str) -> Union[str, None]:
        """Get IP address of a mail server."""
        try:
            return socket.gethostbyname(mail_server)
        except socket.gaierror:
            logger.warning(f"Invalid mail server name: {mail_server}")
            return None

    def get_company_name(self, ip_address: str) -> str:
        """Fetch company name associated with an IP address."""
        try:
            w = whois.whois(ip_address)
            return w.org if w.org else "Company name not found."
        except Exception as e:
            logger.warning(f"Error fetching company name for IP {ip_address}: {e}")
            return f"Error fetching company name: {e}"

    async def verify_email(self, email: str) -> EmailVerificationResult:
        """Perform comprehensive email verification."""
        logger.info(f"Starting verification for email: {email}")
        if not self.validate_syntax(email):
            logger.warning(f"Invalid email syntax for {email}")
            return EmailVerificationResult(email=email, is_valid_syntax=False)

        domain = email.split('@')[1]
        is_valid_domain = await self.verify_domain(domain)
        has_mx_record = await self.check_mx_records(domain) if is_valid_domain else False
        is_disposable = self.is_disposable(email)
        
        mx_records = self.get_mx_records(domain)
        mx_details = []
        if isinstance(mx_records, list):
            for record in mx_records:
                ip_address = self.get_ip_address(record["mail_server"])
                company_name = self.get_company_name(ip_address) if ip_address else "N/A"
                mx_details.append({
                    "mail_server": record["mail_server"],
                    "preference": record["preference"],
                    "ip_address": ip_address or "N/A",
                    "company_name": company_name
                })

        result = EmailVerificationResult(
            email=email,
            is_valid_syntax=True,
            is_valid_domain=is_valid_domain,
            has_mx_record=has_mx_record,
            is_disposable=is_disposable,
            verification_date=datetime.now().isoformat(),
            mx_details=mx_details
        )

        await self.db_manager.save_verification(result)
        logger.info(f"Verification result for {email}: {result}")
        return result

    async def verify_multiple_domains(self, domains: List[str]) -> List[bool]:
        """Verify multiple domains concurrently, with error handling."""
        logger.info(f"Starting verification for multiple domains: {domains}")
        
        async def handle_domain_verification(domain: str):
            try:
                return await self.verify_domain(domain)
            except Exception as e:
                logger.error(f"Error verifying domain {domain}: {e}")
                return False

        tasks = [handle_domain_verification(domain) for domain in domains]
        results = await asyncio.gather(*tasks)
        logger.info(f"Verification results for multiple domains: {results}")
        return results
