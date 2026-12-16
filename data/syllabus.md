# Azure Tamizha – Zero to Cloud Engineer (Microsoft Azure in Tamil)


**47 lessons, 64 videos** (about 13 days at 5 videos/day)


## Module 0: Welcome

### Lesson 1: Welcome: Course Roadmap and Cloud Careers / இந்த Course யாருக்கு? Cloud Engineer ஆக என்ன தேவை?  (1 part(s))
- Who this course is for (no IT background needed)
- What a Cloud Engineer does in a normal work day
- Jobs and career paths in cloud
- What you need: a laptop, internet and daily practice
- How to follow this course: in order, practise, ask doubts in comments


## Module 1: Computer Basics from Zero

### Lesson 2: What is a Computer? Hardware vs Software / Computer-னா என்ன? Hardware vs Software  (1 part(s))
- Input, process, output – the basic idea of a computer
- Hardware with everyday examples
- Software: system software vs application software
- How hardware and software work together

### Lesson 3: CPU, RAM and Storage Made Simple / CPU, RAM, Storage – எளிமையா புரிஞ்சுக்கலாம்  (1 part(s))
- CPU – the brain (the cook in a kitchen)
- RAM – the working table
- Storage – HDD vs SSD (the store room)
- Why more CPU and RAM make apps faster
- Units: KB, MB, GB, TB

### Lesson 4: Operating Systems: Windows vs Linux / Operating System – Windows, Linux என்ன வித்தியாசம்?  (1 part(s))
- What an Operating System does
- Windows, Linux and macOS
- Desktop OS vs Server OS
- Why most servers run Linux

### Lesson 5: Files, Folders and Applications / Files, Folders, Apps – ஒரு App எப்படி ஓடுது?  (1 part(s))
- Files and folders
- File extensions (.txt, .jpg, .exe)
- Installing an application
- What happens when you open an app (storage to RAM to CPU)

### Lesson 6: Linux Basic Commands for Beginners / Linux Basic Commands – பயப்படாம கத்துக்கலாம்  (2 part(s))
- Terminal and shell – what they are
- Moving around: pwd, ls, cd
- Working with files: mkdir, touch, cp, mv, rm, cat
- sudo and installing software with apt
- Checking the system: top, df, free
- **Practice:** Open WSL on Windows (or any free online Linux terminal) and try pwd, ls, mkdir test, cd test, touch a.txt, ls.


## Module 2: Internet and Networking Basics

### Lesson 7: How Does the Internet Work? / Internet எப்படி வேலை செய்யுது?  (1 part(s))
- Network vs Internet
- Client and server
- Browser, website and web server
- What happens when you open a website (simple flow)

### Lesson 8: What is a Server and a Data Center? / Server-னா என்ன? Data Center-னா என்ன?  (1 part(s))
- Server vs a normal computer
- Types of servers: web, database, file
- Data center: power, cooling, security
- Problems of running your own servers

### Lesson 9: IP Address Explained / IP Address – வீட்டு முகவரி மாதிரி  (1 part(s))
- What an IP address is
- IPv4 format (four numbers)
- Public IP vs Private IP
- How to see your own IP address
- **Practice:** Run ipconfig on Windows (or ip a on Linux) and find your private IP address.

### Lesson 10: DNS and Domain Names / DNS – Phone Contacts மாதிரி  (1 part(s))
- What a domain name is
- What DNS does
- DNS lookup step by step
- Using nslookup
- **Practice:** Run nslookup google.com and see the IP address it returns.

### Lesson 11: Ports and Protocols: HTTP, HTTPS, SSH, RDP / Ports & Protocols – HTTP, HTTPS, SSH, RDP  (1 part(s))
- What a port is (door numbers in a building)
- What a protocol is
- Common ports: HTTP 80, HTTPS 443, SSH 22, RDP 3389
- Why HTTPS matters

### Lesson 12: Router, Firewall and Subnet / Router, Firewall, Subnet – எளிமையா  (2 part(s))
- Router and switch – what each does
- Firewall: allow and deny rules
- What a subnet is
- CIDR basics (/24, /16)
- Private IP ranges


## Module 3: Virtualization and Cloud Concepts

### Lesson 13: Virtualization / Virtualization – ஒரே Computer-ல பல Computer  (1 part(s))
- The problem: one app per physical server
- Hypervisor
- Virtual Machine
- Benefits of virtualization

### Lesson 14: What is Cloud Computing? / Cloud Computing-னா என்ன? (வாடகை வீடு vs சொந்த வீடு)  (1 part(s))
- On-premises vs cloud
- A simple definition of cloud computing
- Cloud providers: Azure, AWS, Google Cloud
- Cloud apps you already use every day

### Lesson 15: Benefits of Cloud / Cloud-ன் நன்மைகள் – Scalability, High Availability, Pay-as-you-go  (1 part(s))
- Scalability and elasticity
- High availability and reliability
- Pay-as-you-go
- Global reach
- Security and manageability

### Lesson 16: IaaS, PaaS and SaaS / IaaS, PaaS, SaaS – Pizza Example-ல புரிஞ்சுக்கலாம்  (2 part(s))
- IaaS with examples
- PaaS with examples
- SaaS with examples
- Who manages what in each model
- Choosing the right model

### Lesson 17: Public, Private and Hybrid Cloud / Public, Private, Hybrid Cloud – எது எப்போ?  (1 part(s))
- Public cloud
- Private cloud
- Hybrid cloud
- Multi-cloud
- When to use which

### Lesson 18: Shared Responsibility Model / Shared Responsibility – யாரு எதுக்கு பொறுப்பு?  (1 part(s))
- The idea of shared responsibility
- On-premises vs IaaS vs PaaS vs SaaS
- What is always the customer's job (data, accounts, access)
- Real examples

### Lesson 19: CapEx vs OpEx and Cloud Pricing Basics / CapEx vs OpEx – Cloud Cost எப்படி கணக்கிடுறாங்க?  (1 part(s))
- CapEx – buying up front
- OpEx – paying as you use
- Consumption-based pricing
- What affects cloud cost
- Basic ways to save money


## Module 4: Getting Started with Azure

### Lesson 20: Introduction to Microsoft Azure / Microsoft Azure அறிமுகம் – AWS, GCP-ஓட ஒப்பீடு  (1 part(s))
- What Microsoft Azure is
- Main service categories (compute, storage, networking, databases, identity)
- Azure vs AWS vs Google Cloud
- Azure jobs in the market

### Lesson 21: Create Your Free Azure Account Safely / Azure Free Account Create பண்றது எப்படி? (Safe-ஆ)  (1 part(s))
- What the free account offers (check the official page for current details)
- Sign-up steps
- Why card verification is asked
- Staying safe: budgets, alerts and deleting unused resources
- **Practice:** Create your free Azure account and set a small monthly budget with an email alert in Cost Management.

### Lesson 22: Azure Portal Tour / Azure Portal Tour – எங்க என்ன இருக்கு?  (1 part(s))
- Signing in to the portal
- Home page, search bar and menu
- All resources and dashboards
- Cloud Shell button and settings
- **Practice:** Sign in to portal.azure.com, search for 'Resource groups' and pin it to your dashboard.

### Lesson 23: Regions and Availability Zones / Regions & Availability Zones – Azure உலகம் முழுக்க  (1 part(s))
- What a region is
- Region pairs
- Availability Zones
- Choosing a region: distance, rules, cost

### Lesson 24: Azure Hierarchy: Management Groups, Subscriptions, Resource Groups / Management Group, Subscription, Resource Group – Azure அமைப்பு  (2 part(s))
- Resource
- Resource Group
- Subscription
- Management Group
- Organizing a company with this hierarchy
- **Practice:** Create a resource group named rg-practice in a region near you.

### Lesson 25: Azure Resource Manager, Tags and Cloud Shell / Resource Manager, Tags, Cloud Shell – முதல் Command  (1 part(s))
- Azure Resource Manager (ARM) – what it does
- Tags for organizing resources
- Cloud Shell: Bash and PowerShell
- A first Azure CLI command: az group list
- **Practice:** Open Cloud Shell, run az group list, then add a tag env=practice to your resource group.


## Module 5: Compute

### Lesson 26: Azure Virtual Machines – Concept / Azure Virtual Machine – Concept புரிஞ்சுக்கலாம்  (1 part(s))
- What an Azure VM is
- When to use a VM
- Parts of a VM: disk, network card, IP, NSG
- What decides VM cost (size, OS, running hours)

### Lesson 27: Create a VM and Connect with SSH and RDP / VM Create பண்ணி SSH / RDP-ல Connect பண்ணலாம்  (2 part(s))
- Portal steps to create a Linux VM
- What changes for a Windows VM
- Connecting with SSH
- Connecting with RDP
- Stop (deallocate) and delete to save money
- **Practice:** Create a small Linux VM, connect with SSH, run pwd and ls, then delete the VM.

### Lesson 28: VM Sizes, Disks, Availability Sets and Scale Sets / VM Sizes, Disks, Availability Sets, Scale Sets  (2 part(s))
- VM size families
- Managed disk types
- Availability Sets
- Availability Zones for VMs
- Virtual Machine Scale Sets

### Lesson 29: Azure App Service / Azure App Service – Server இல்லாம Website  (2 part(s))
- PaaS web hosting idea
- App Service plan
- Creating and deploying a simple web app
- Scaling and custom domain basics
- **Practice:** Create a web app on the free tier of App Service and open its default URL.

### Lesson 30: Containers and Azure Functions – Introduction / Containers & Azure Functions – ஒரு அறிமுகம்  (1 part(s))
- What a container is (vs a VM)
- Docker – the basic idea
- Azure Container Instances and AKS – overview
- Serverless and Azure Functions


## Module 6: Storage and Databases

### Lesson 31: Azure Storage Account / Azure Storage Account – Blob, Files, Queue, Table  (2 part(s))
- What a storage account is
- Blob storage
- Azure Files
- Queue and Table storage
- Uploading a file
- **Practice:** Create a storage account, make a blob container and upload one image.

### Lesson 32: Storage Redundancy and Access Tiers / Storage Redundancy & Access Tiers – Data பத்திரம்  (1 part(s))
- LRS
- ZRS
- GRS and GZRS
- Hot, Cool, Cold and Archive tiers

### Lesson 33: Azure SQL Database and Cosmos DB / Azure SQL & Cosmos DB – Database அறிமுகம்  (2 part(s))
- What a database is (tables, rows)
- Relational vs NoSQL
- Azure SQL Database
- Azure Cosmos DB
- Choosing between them


## Module 7: Azure Networking

### Lesson 34: Virtual Network and Subnets / Virtual Network & Subnets – Azure-ல உங்க Network  (2 part(s))
- What a Virtual Network (VNet) is
- Address space
- Subnets
- Private communication between resources
- Public IP addresses
- **Practice:** Create a VNet 10.0.0.0/16 with two subnets: web (10.0.1.0/24) and db (10.0.2.0/24).

### Lesson 35: Network Security Groups / NSG – உங்க Network-க்கு Security Guard  (1 part(s))
- What an NSG does
- Inbound and outbound rules
- Rule priority
- Attaching an NSG to a subnet or network card
- **Practice:** Add an NSG rule that allows SSH (port 22) only from your own public IP.

### Lesson 36: Load Balancer vs Application Gateway / Load Balancer vs Application Gateway – எது எப்போ?  (2 part(s))
- Why we need load balancing
- Azure Load Balancer (layer 4)
- Application Gateway (layer 7) and WAF
- Comparing them with examples

### Lesson 37: VNet Peering, VPN Gateway and Azure DNS / VNet Peering, VPN Gateway, Azure DNS  (2 part(s))
- VNet peering
- VPN Gateway: site-to-site and point-to-site
- ExpressRoute – overview
- Azure DNS and Private DNS


## Module 8: Identity, Security and Governance

### Lesson 38: Microsoft Entra ID / Microsoft Entra ID (பழைய பெயர் Azure AD) – Users & Groups  (2 part(s))
- What identity means in the cloud
- Microsoft Entra ID (formerly Azure Active Directory)
- Users and groups
- Tenants vs subscriptions
- **Practice:** Create a test user and a group in Microsoft Entra ID and add the user to the group.

### Lesson 39: Authentication, Authorization and MFA / Authentication vs Authorization, MFA – Login பாதுகாப்பு  (1 part(s))
- Authentication vs authorization
- Multi-factor authentication (MFA)
- Conditional Access – the idea
- Single Sign-On (SSO)

### Lesson 40: Role-Based Access Control (RBAC) / RBAC – யாருக்கு என்ன Access?  (2 part(s))
- Security principal, role and scope
- Built-in roles: Owner, Contributor, Reader
- Assigning roles at different scopes
- Least privilege
- **Practice:** Give your test user the Reader role on rg-practice and check what they can see.

### Lesson 41: Azure Policy and Resource Locks / Azure Policy & Locks – Rules போடலாம்  (1 part(s))
- Azure Policy
- Initiatives
- Resource locks: Delete and ReadOnly
- Using tags for governance
- **Practice:** Add a Delete lock on rg-practice and try deleting it to see the lock work.

### Lesson 42: Key Vault and Defender for Cloud / Key Vault & Defender for Cloud – Secrets பாதுகாப்பு  (1 part(s))
- Secrets, keys and certificates
- Azure Key Vault
- Microsoft Defender for Cloud and secure score
- Security best practices for beginners


## Module 9: Cost, Monitoring and Backup

### Lesson 43: Cost Management, Pricing Calculator and Budgets / Cost Management, Pricing Calculator, Budgets – Bill Control  (1 part(s))
- Azure Pricing Calculator
- Total cost of ownership – the idea
- Cost analysis in Cost Management
- Budgets and alerts
- Azure Advisor cost recommendations
- **Practice:** Use the Pricing Calculator to estimate one small Linux VM running all month.

### Lesson 44: Azure Monitor and Alerts / Azure Monitor & Alerts – பிரச்சனை வரும் முன்னாடியே தெரியும்  (2 part(s))
- Metrics vs logs
- Azure Monitor
- Log Analytics workspace
- Alerts and action groups

### Lesson 45: Azure Backup and Site Recovery / Azure Backup & Site Recovery – Data தொலையாம  (2 part(s))
- Why backup matters
- Recovery Services vault
- Backing up a VM
- Azure Site Recovery – disaster recovery idea
- RPO and RTO


## Module 10: Career

### Lesson 46: AZ-900 Exam Guide / AZ-900 Exam – எப்படி Prepare பண்ணலாம்?  (1 part(s))
- What the AZ-900 certification is
- Main exam areas (check the official study guide)
- Free preparation with Microsoft Learn
- Exam-day tips

### Lesson 47: AZ-104 Roadmap, Projects, Resume and Interviews / AZ-104 Roadmap, Projects, Resume, Interview – அடுத்த Step  (2 part(s))
- What AZ-104 covers
- Hands-on project ideas for your portfolio
- Resume and LinkedIn tips
- Common interview questions
- Your next steps after this course
