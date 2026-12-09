# Customer Support and Product Guide

**Document ID:** SUP-KB-003 | **Effective Date:** January 1, 2026 | **Owner:** Customer Success & Billing Operations

## 1. Purpose and Scope
This guide serves as the single source of truth for CloudDesk support workflows, Service Level Agreements (SLAs), escalation paths, subscription plans, refund eligibility, and account recovery procedures.

## 2. Support Channels and Operating Hours
Customers can create a support ticket through the **Help Center** portal or by emailing **support@example.com**. The support team acknowledges new tickets within **1 business day**. Standard support hours are **Monday to Friday, 9:00 AM to 6:00 PM India Standard Time (IST)**, excluding company-declared holidays. Priority 1 production outages are monitored 24/7 by the on-call SRE rotation.

## 3. Incident Priority Levels and SLA Matrix

| Priority | Severity Definition | Initial Response Target | Update Cadence | Examples |
|---|---|---|---|---|
| **Priority 1 (Critical)** | Complete production outage or data loss risk | **1 hour** | Every 2 hours | Login down for all users, API returning 500s |
| **Priority 2 (High)** | High-impact service degradation, workaround exists | **4 business hours** | Every 4 business hours | Slow dashboard queries, webhook delays |
| **Priority 3 (Normal)** | Normal product questions, single-user bug | **1 business day** | Every 2 business days | How to export CSV, role permission setup |
| **Priority 4 (Low)** | Cosmetic UI glitches, feature requests | **3 business days** | On status change | Minor alignment bug, dark-mode enhancement |

## 4. Escalation Procedure
A ticket may be escalated to the support lead when the SLA response target is missed, the customer requests management review, or the issue affects multiple enterprise workspaces. **Security incidents** (suspected breach, exposed API tokens, unauthorized login) must be escalated immediately to **IT Security** and must not wait for the normal support queue.

## 5. CloudDesk Subscription Plans

### Product: CloudDesk Basic
CloudDesk Basic supports **5 users**, **10 GB** shared storage, email support, and **1 workspace**. The monthly subscription price is **INR 999**. Best suited for freelancers and early-stage micro-teams.

### Product: CloudDesk Team
CloudDesk Team supports **25 users**, **100 GB** shared storage, priority email support, and **5 workspaces**. The monthly subscription price is **INR 4,999**. Includes automated daily backups and SAML SSO add-on eligibility.

### Product: CloudDesk Business
CloudDesk Business supports **100 users**, **1 TB** shared storage, priority support (with dedicated Slack channel), and **unlimited workspaces**. The monthly subscription price is **INR 14,999**. Includes 99.95% uptime SLA, audit logs, and role-based access controls.

| Feature | CloudDesk Basic | CloudDesk Team | CloudDesk Business |
|---|---|---|---|
| Monthly Price | INR 999 | INR 4,999 | INR 14,999 |
| Included Users | 5 users | 25 users | 100 users |
| Shared Storage | 10 GB | 100 GB | 1 TB |
| Workspaces | 1 workspace | 5 workspaces | Unlimited |
| Support Tier | Email | Priority Email | Priority + Dedicated Channel |

## 6. Refunds, Upgrades, and Cancellations
- **Cancellations**: A subscription cancellation stops the next renewal; access remains active until the end of the paid billing period.
- **Refunds**: Refund requests must be submitted within **7 calendar days** of the original payment and are reviewed by Billing. Approved refunds are returned to the original payment method within 5–7 business days.
- **Plan Upgrades**: Upgrading mid-cycle takes effect immediately with pro-rated billing for the remaining days of the current month. Downgrades take effect on the next billing renewal date.

## 7. Password Reset and Account Recovery
Users can reset passwords using the **Forgot Password** link on the sign-in page. The reset link expires after **30 minutes** and can only be used once. If a user no longer has access to the registered email (for example, an employee left the company), the workspace **account owner** must contact `support@example.com` and complete identity verification (company domain check + last invoice ID) before ownership is transferred.

## 8. Onboarding New CloudDesk Workspaces
When a customer subscribes to **CloudDesk Team** or **CloudDesk Business**, their workspace administrator receives an automated onboarding email containing:
1. Admin console login URL and initial SSO/MFA setup instructions.
2. Quick-start guide for inviting team members, configuring role-based access (`Admin`, `Editor`, `Viewer`), and setting up daily backup schedules.
3. Webhook and REST API key generation instructions (for Business tier integrations).

## 9. Scheduled Maintenance and Status Page
Planned platform maintenance windows are scheduled on **Sundays between 2:00 AM and 4:00 AM IST** with at least 72 hours' advance email notice to workspace administrators. Real-time uptime, incident updates, and historical availability metrics are published on the public CloudDesk Status Page.

## 10. Data Export, Backup, and Account Deletion
- **Self-Service Export**: Workspace admins can export all workspace records in JSON or CSV format at any time from **Settings → Data Export**.
- **Automated Backups**: CloudDesk Team and Business workspaces are backed up daily with 30-day point-in-time recovery.
- **Account Termination**: Upon subscription cancellation, workspace data remains accessible in read-only export mode for 30 calendar days after the billing period ends, after which it is permanently purged in accordance with our Data Retention schedule.

## 11. Customer Support Troubleshooting Checklist (For Agents)
Before escalating a Priority 2 or Priority 3 ticket to Engineering, support agents must verify and document:
1. Customer workspace ID, subscription tier (`Basic`, `Team`, or `Business`), and affected user email.
2. Exact timestamp (in UTC/IST), browser/OS version, and HTTP status code or error message screenshot.
3. Steps to reproduce the issue and whether the issue affects one user or the entire workspace.
4. Verification that the customer is not exceeding their tier's storage quota (10 GB / 100 GB / 1 TB) or user seat limit (5 / 25 / 100).

## 12. Frequently Asked Questions (Customers)
- **Can I switch from CloudDesk Basic to CloudDesk Team mid-month?** Yes. Upgrades take effect immediately, and Billing charges only the pro-rated difference for the remainder of the current billing cycle.
- **What happens if my team exceeds 10 GB on CloudDesk Basic?** Existing files remain safe and readable, but new file uploads are paused until you free up space or upgrade to CloudDesk Team (100 GB).
- **How do I add more than 100 users on CloudDesk Business?** Contact `support@example.com` or your Account Manager for custom Enterprise seat packs and dedicated VPC deployment options.
- **Are refunds available after 10 days of purchase?** Standard refunds apply within **7 calendar days** of the original payment. Requests after 7 days require exceptional Billing Lead approval (for example, documented duplicate billing).
