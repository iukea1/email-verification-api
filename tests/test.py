import requests
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import asyncio
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint
import aiohttp
import sys

# Initialize Rich console for better output formatting
console = Console()

# Test email addresses
TEST_EMAILS = {
    # Real company domains
    "real_corporate": [
        "jane.doe@example.com",
        "support@apple.com",
        "contact@amazon.com",
        "support@google.com",
        "info@adobe.com",
        "contact@salesforce.com",
        "support@oracle.com",
        "info@ibm.com",
    ],
    
    # Major email providers
    "real_email_providers": [
        "no-such-user@example.com",
        "user@outlook.com",
        "example@yahoo.com",
        "test@hotmail.com",
        "user@aol.com",
        "contact@protonmail.com",
        "test@icloud.com",
    ],
    
    # Disposable/temporary email domains
    "disposable": [
        "test@tempmail.com",
        "user@10minutemail.com",
        "test@guerrillamail.com",
        "user@throwawaymail.com",
        "test@mailinator.com",
    ],
    
    # Invalid format emails
    "invalid_format": [
        "invalid.email@",
        "@invalid.com",
        "no-at-sign.com",
        "double@@at.com",
        "spaces in@email.com",
    ],
    
    # Non-existent domains
    "non_existent": [
        "test@nonexistentdomain123456.com",
        "user@fakesdomain789.org",
        "contact@thisisnotarealdomain.com",
        "info@completelyfakedomain.net",
        "test@invaliddomain.invalidtld",
    ]
}

class EmailVerificationTester:
    def __init__(self, base_url="http://localhost:8001"):
        self.base_url = base_url
        self.results = []
        self.start_time = None
        self.end_time = None
        self._session = None

    async def _init_session(self):
        """Initialize aiohttp session with proper timeout"""
        if self._session is None:
            timeout = aiohttp.ClientTimeout(total=30)
            self._session = aiohttp.ClientSession(timeout=timeout)

    async def close(self):
        """Close the aiohttp session"""
        if self._session:
            await self._session.close()
            self._session = None

    async def verify_email(self, email: str, category: str) -> dict:
        """Verify a single email address using async HTTP request."""
        await self._init_session()
        try:
            async with self._session.post(
                f"{self.base_url}/verify-email",
                json={"email": email},
                headers={"X-Test-Category": category}
            ) as response:
                status_code = response.status
                if status_code == 200:
                    result = await response.json()
                    verification_result = result.get('verification_result', {})
                    email_details = result.get('email', {})
                    
                    return {
                        "email": email,
                        "category": category,
                        "status": "success",
                        "result": {
                            "is_valid_syntax": email_details.get('is_valid_syntax', False),
                            "is_valid_domain": email_details.get('is_valid_domain', False),
                            "has_mx_record": email_details.get('has_mx_record', False),
                            "is_disposable": email_details.get('is_disposable', False),
                            "verification_date": email_details.get('verification_date'),
                            "mx_details": email_details.get('mx_details', [])
                        },
                        "status_code": status_code
                    }
                else:
                    error_msg = await response.text()
                    return {
                        "email": email,
                        "category": category,
                        "status": "error",
                        "error": f"HTTP {status_code}: {error_msg}",
                        "status_code": status_code
                    }
                    
        except asyncio.TimeoutError:
            return {
                "email": email,
                "category": category,
                "status": "error",
                "error": "Request timed out",
                "status_code": None
            }
        except Exception as e:
            return {
                "email": email,
                "category": category,
                "status": "error",
                "error": str(e),
                "status_code": None
            }

    async def verify_dns(self, domain: str) -> dict:
        """Perform DNS lookup for a domain."""
        await self._init_session()
        try:
            async with self._session.get(
                f"{self.base_url}/dns-lookup/{domain}"
            ) as response:
                return await response.json()
        except Exception as e:
            return {"error": str(e)}

    async def run_tests(self):
        """Run tests for all email addresses asynchronously."""
        self.start_time = datetime.now()
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("[cyan]Running email verification tests...", total=None)
            
            # Create list of test cases
            test_cases = [
                (email, category)
                for category, emails in TEST_EMAILS.items()
                for email in emails
            ]
            
            # Run tests concurrently with rate limiting
            self.results = await asyncio.gather(
                *[self.verify_email(email, category) for email, category in test_cases]
            )
            
            progress.update(task, completed=len(test_cases))
        
        self.end_time = datetime.now()

    def generate_report(self):
        """Generate a detailed report of the test results."""
        if not self.results:
            console.print("[red]No test results available. Run tests first.[/red]")
            return

        # Create summary table
        summary_table = Table(
            title="Email Verification Test Summary",
            show_header=True,
            header_style="bold magenta"
        )
        summary_table.add_column("Category", style="cyan")
        summary_table.add_column("Total", justify="right")
        summary_table.add_column("Success", justify="right", style="green")
        summary_table.add_column("Failed", justify="right", style="red")
        summary_table.add_column("Success Rate", justify="right")

        # Calculate statistics
        categories = {}
        for result in self.results:
            cat = result["category"]
            if cat not in categories:
                categories[cat] = {"total": 0, "success": 0, "failed": 0}
            
            categories[cat]["total"] += 1
            if result["status"] == "success" and result.get("status_code") == 200:
                categories[cat]["success"] += 1
            else:
                categories[cat]["failed"] += 1

        # Add rows to summary table
        for cat, stats in categories.items():
            success_rate = (stats["success"] / stats["total"]) * 100
            summary_table.add_row(
                cat,
                str(stats["total"]),
                str(stats["success"]),
                str(stats["failed"]),
                f"{success_rate:.1f}%"
            )

        # Print summary information
        console.print("\n[bold blue]Email Verification Test Report[/bold blue]")
        console.print(f"Test started at: {self.start_time}")
        console.print(f"Test duration: {self.end_time - self.start_time}")
        console.print(f"Total emails tested: {len(self.results)}")
        console.print(summary_table)

        # Create detailed results table
        results_table = Table(
            title="\nDetailed Test Results",
            show_header=True,
            header_style="bold magenta"
        )
        results_table.add_column("Email", style="cyan", no_wrap=True)
        results_table.add_column("Category", style="blue")
        results_table.add_column("Status", width=10)
        results_table.add_column("Details", width=50)

        # Add rows to detailed results table
        for result in self.results:
            status_style = "green" if result["status"] == "success" and result.get("status_code") == 200 else "red"
            
            if result["status"] == "success":
                r = result["result"]
                details = (
                    f"✓ Syntax: {'Yes' if r['is_valid_syntax'] else 'No'}\n"
                    f"✓ Domain: {'Yes' if r['is_valid_domain'] else 'No'}\n"
                    f"✓ MX Record: {'Yes' if r['has_mx_record'] else 'No'}\n"
                    f"✓ Disposable: {'Yes' if r['is_disposable'] else 'No'}"
                )
            else:
                details = result.get("error", "Unknown error")

            results_table.add_row(
                result["email"],
                result["category"],
                f"[{status_style}]{result['status']}[/{status_style}]",
                details
            )

        console.print(results_table)

        # Save results to file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"email_verification_results_{timestamp}.json"
        
        report_data = {
            "test_info": {
                "start_time": str(self.start_time),
                "end_time": str(self.end_time),
                "duration": str(self.end_time - self.start_time),
                "total_tests": len(self.results)
            },
            "summary": categories,
            "detailed_results": self.results
        }
        
        with open(filename, 'w') as f:
            json.dump(report_data, f, indent=2)
        
        console.print(f"\n[green]Results saved to: {filename}[/green]")

async def main():
    try:
        # Initialize tester
        tester = EmailVerificationTester()
        
        # Run tests
        await tester.run_tests()
        
        # Generate report
        tester.generate_report()
        
        # Cleanup
        await tester.close()
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Test interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[red]Error during test execution: {str(e)}[/red]")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
