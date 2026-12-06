#build a python script that will parse the DNS data and return the MX record for a given domain name include mail server name and IP address, and the company name that owns the mail server.
# The script should be able to handle the following cases:
# - The domain has no MX records
# - The domain has multiple MX records
# - The domain has a CNAME record
# - The domain has an invalid TLD
# - The domain has an invalid hostname
# - The domain has an invalid IP address
# - The domain has an invalid mail server name
# - The domain has an invalid company name
# - The domain has an invalid mail server IP address
# - The domain has an invalid mail server hostname
# - The domain has an invalid mail server domain
# - The domain has an invalid mail server TLD
# - The domain has an invalid mail server company name
# - The domain has an invalid mail server IP address
# - The domain has an invalid mail server hostname
# - The domain has an invalid mail server domain
# - The domain has an invalid mail server TLD



import dns.resolver
import socket
import whois

def get_mx_records(domain):
    try:
        answers = dns.resolver.resolve(domain, 'MX')
        mx_records = [(rdata.exchange.to_text(), rdata.preference) for rdata in answers]
        return mx_records
    except dns.resolver.NoAnswer:
        return "No MX records found."
    except dns.resolver.NXDOMAIN:
        return "Invalid domain name."
    except dns.resolver.NoNameservers:
        return "No name servers found for this domain."
    except Exception as e:
        return f"An error occurred: {e}"

def get_ip_address(mail_server):
    try:
        return socket.gethostbyname(mail_server)
    except socket.gaierror:
        return "Invalid mail server name."

def get_company_name(ip_address):
    try:
        w = whois.whois(ip_address)
        return w.org if w.org else "Company name not found."
    except Exception as e:
        return f"An error occurred while fetching company name: {e}"

def main():
    domain = input("Enter the domain name: ")
    mx_records = get_mx_records(domain)
    
    if isinstance(mx_records, str):
        print(mx_records)
        return
    
    for mail_server, preference in mx_records:
        ip_address = get_ip_address(mail_server)
        if "Invalid" in ip_address:
            print(f"Mail server: {mail_server}, Error: {ip_address}")
            continue
        
        company_name = get_company_name(ip_address)
        print(f"Mail server: {mail_server}, IP address: {ip_address}, Company name: {company_name}")
        


if __name__ == "__main__":
    main()
