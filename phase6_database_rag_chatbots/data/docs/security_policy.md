# Information Security Policy

**Document ID:** SEC-POL-002 | **Effective Date:** January 1, 2026 | **Owner:** Chief Information Security Officer (CISO) & IT Security

## 1. Purpose and Scope
This policy protects company, customer, and partner data against unauthorized access, accidental disclosure, ransomware, and credential compromise. It applies to all employees, contractors, interns, and third-party vendors accessing company networks, cloud environments, source repositories, or endpoints.

## 2. Passwords and Multi-Factor Authentication (MFA)
Company accounts must use unique passwords (minimum 14 characters) stored in the approved enterprise password manager and **multi-factor authentication (MFA)** using hardware security keys or authenticator apps (SMS OTP is discouraged). Passwords must not be shared, reused across personal accounts, written on sticky notes, or stored in plain-text documents or `.env` files committed to Git. Suspected credential exposure must be reported immediately to IT Security.

## 3. Device and Endpoint Security
Company laptops and workstations must enforce:
- **Full-disk encryption** (FileVault on macOS, BitLocker on Windows, LUKS on Linux).
- **Automatic screen lock** after **5 minutes** of inactivity.
- **Current OS and browser security updates** applied within 72 hours of critical patch release.
- **Managed Endpoint Detection & Response (EDR)** active at all times.
Employees must not disable endpoint protection, bypass MDM profiles, or install unapproved software, browser extensions, or pirated utilities.

## 4. Public Wi-Fi and Network Access
Employees should avoid accessing confidential systems on public Wi-Fi (airports, hotels, cafes). When public Wi-Fi is unavoidable, connect through the **company VPN** before opening any internal app, disable automatic Wi-Fi joining, and avoid sensitive administrative work on shared or untrusted devices.

## 5. Data Classification and Handling Matrix

| Classification | Examples | Storage & Sharing Rules | External Sharing |
|---|---|---|---|
| **Public** | Marketing brochures, public docs, blog posts | Standard cloud drives | Allowed openly |
| **Internal** | Org charts, sprint notes, internal SOPs | Company workspace only | Requires business need |
| **Confidential** | Source code, customer lists, financial forecasts | Encrypted company drives & private repos | NDA + approved secure transfer only |
| **Restricted** | PII, payment tokens, production DB credentials, API keys | Vault / KMS / encrypted secrets manager only | Prohibited without CISO sign-off |

Personal email (`@gmail.com`) and public file-sharing links (`Anyone with the link`) must not be used for company Confidential or Restricted data.

## 6. AI Tools and Code Security
Employees must never paste Restricted data, customer PII, production database dumps, or private API keys into unapproved public AI chatbots. Only enterprise-approved AI coding assistants or self-hosted internal Ollama endpoints (`192.168.1.195:11434` / VPC models) may process internal codebases.

## 7. Security Incidents and Reporting
Report a lost/stolen device, suspected phishing message, accidental data disclosure, malware alert, or unusual account activity to the IT help desk and IT Security (`security@example.com`) **immediately** (within 1 hour of discovery). Do not delete potential log evidence, power off a compromised server without guidance, or attempt to investigate the incident independently.

## 8. Phishing and Social Engineering
Do not open unexpected attachments (`.zip`, `.iso`, `.xlsm`, `.exe`) or enter credentials after following an email or SMS link. Verify urgent wire-transfer or gift-card requests via a secondary voice channel. Report suspicious messages using the **Report Phishing** button in your mail client. IT Security will assess the message and advise users.

## 9. Access Control and Offboarding
Access is granted according to job responsibility and **least privilege**. Production database access requires a ticket with time-bound approval. Managers must submit an access-removal request in the IT portal at least 24 hours before an employee changes role or leaves the company. Shared accounts are prohibited unless formally approved by IT Security with rotating vault credentials.

## 10. Data Retention and Legal Holds
Business records must be retained according to the approved corporate records schedule (minimum 7 years for financial and tax ledgers). Employees must not independently delete legal, finance, audit logs, or customer records subject to an active legal retention hold.

## 11. Software Development, Git, and Secret Management
- **No Secrets in Source Code**: API keys, database passwords, OAuth client secrets, private SSH keys, and `.env` files containing real credentials must **never** be committed to Git repositories. Always use `.env.example` templates with blank placeholders.
- **Dependency & Container Hygiene**: Third-party libraries must be vetted for known CVEs before production deployment. Docker images should run as non-root users with minimal base layers.
- **Code Review & Branch Protection**: Production (`main`) branches require at least one peer code review, passing automated tests, and secret-scanning checks before merging.

## 12. Third-Party Vendor and Cloud Security
- **Vendor Assessment**: Any SaaS vendor or external API processing Internal, Confidential, or Restricted company data must complete an IT Security Vendor Risk Assessment (VRA) and sign a Data Processing Agreement (DPA) prior to procurement.
- **Cloud IAM**: Cloud accounts (AWS, GCP, Azure) must enforce MFA on all console logins, disable root access keys, and scope IAM roles strictly to required resources.

## 13. Physical Office and Clean-Desk Standards
- **Badge Access**: Employees must wear company ID badges visibly inside office premises and must never tailgate or hold secure doors open for unbadged visitors. All visitors must sign in at reception and be escorted at all times.
- **Clean Desk Policy**: Printed Confidential documents, notebooks with sensitive architecture diagrams, and removable USB drives must be locked in pedestals at the end of each workday. Whiteboards containing sensitive data must be erased after meetings.
- **Removable Media**: Unencrypted USB flash drives and external personal hard drives are blocked by endpoint policy on company laptops unless an explicit business exception is granted by IT Security.

## 14. Security Awareness Training and Phishing Simulations
All employees must complete mandatory **Annual Information Security & Privacy Training** within 30 days of joining and annually thereafter. IT Security conducts periodic simulated phishing exercises; employees who click simulated phishing links are enrolled in a brief refresher module to reinforce safe email verification habits.

## 15. Incident Response Escalation Matrix

| Incident Type | First Contact | Notification SLA | Immediate Employee Action |
|---|---|---|---|
| Lost or Stolen Laptop/Phone | IT Help Desk + `security@example.com` | **Within 1 hour** | Do not wait; IT triggers remote wipe & token revocation |
| Suspected Phishing / Malware | Report Phishing button + IT Security | **Immediate** | Disconnect from Wi-Fi, do not forward attachment |
| Accidental External Data Share | Manager + IT Security | **Within 1 hour** | Revoke public link immediately; preserve audit details |
| Leaked API Key / Credential | IT Security + DevOps On-Call | **Within 15 minutes** | Rotate/revoke key immediately; scrub Git history if needed |
