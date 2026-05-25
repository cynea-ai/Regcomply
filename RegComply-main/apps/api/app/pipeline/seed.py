"""Seed the database with real regulatory data, demo organizations, and sample compliance statuses."""
import asyncio
import uuid
import random
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from app.database import engine, async_session
from app.models import Base
from app.models.organization import Organization
from app.models.user import User
from app.models.entity import Entity
from app.models.regulation import Regulation
from app.models.obligation import Obligation
from app.models.compliance_status import ComplianceStatus
from app.models.regulatory_change import RegulatoryChange
from app.models.alert import Alert
from app.services.auth_service import hash_password


REGULATIONS = [
    # US Federal
    {"jurisdiction": "US", "source": "Congress", "title": "Dodd-Frank Wall Street Reform and Consumer Protection Act",
     "reference_number": "Pub.L. 111-203", "effective_date": date(2010, 7, 21), "status": "active",
     "sectors": ["financial_services", "fintech"], "url": "https://www.congress.gov/bill/111th-congress/house-bill/4173",
     "summary": "Comprehensive financial regulation enacted in response to the 2008 crisis. Establishes oversight of systemic risk, regulates derivatives markets, and creates the Consumer Financial Protection Bureau."},
    {"jurisdiction": "US", "source": "FinCEN", "title": "Bank Secrecy Act (BSA) / Anti-Money Laundering",
     "reference_number": "31 USC 5311", "effective_date": date(1970, 10, 26), "status": "active",
     "sectors": ["financial_services", "fintech", "crypto"], "url": "https://www.fincen.gov/resources/statutes-regulations/bank-secrecy-act",
     "summary": "Requires financial institutions to assist government agencies in detecting and preventing money laundering. Mandates reporting of suspicious activities and currency transactions above $10,000."},
    {"jurisdiction": "US", "source": "SEC", "title": "Sarbanes-Oxley Act (SOX)",
     "reference_number": "Pub.L. 107-204", "effective_date": date(2002, 7, 30), "status": "active",
     "sectors": ["financial_services", "technology"], "url": "https://www.congress.gov/bill/107th-congress/house-bill/3763",
     "summary": "Mandates strict reforms to improve financial disclosures and prevent accounting fraud. Establishes PCAOB oversight and requires CEO/CFO certification of financial statements."},
    {"jurisdiction": "US", "source": "FTC", "title": "Gramm-Leach-Bliley Act (GLBA)",
     "reference_number": "Pub.L. 106-102", "effective_date": date(1999, 11, 12), "status": "active",
     "sectors": ["financial_services", "fintech", "data_protection"], "url": "https://www.ftc.gov/legal-library/browse/statutes/gramm-leach-bliley-act",
     "summary": "Requires financial institutions to explain information-sharing practices and to safeguard sensitive data. Establishes the Financial Privacy Rule and Safeguards Rule."},
    {"jurisdiction": "US", "source": "FTC", "title": "Fair Credit Reporting Act (FCRA)",
     "reference_number": "15 USC 1681", "effective_date": date(1970, 10, 26), "status": "active",
     "sectors": ["financial_services", "fintech"], "url": "https://www.ftc.gov/legal-library/browse/statutes/fair-credit-reporting-act",
     "summary": "Promotes accuracy, fairness, and privacy of consumer information in credit reporting. Regulates collection, dissemination, and use of consumer credit information."},
    {"jurisdiction": "US", "source": "CFPB", "title": "Consumer Financial Protection Regulations",
     "reference_number": "12 CFR 1000-1099", "effective_date": date(2011, 7, 21), "status": "active",
     "sectors": ["financial_services", "fintech", "payments"], "url": "https://www.consumerfinance.gov/rules-policy/",
     "summary": "Comprehensive consumer protection regulations covering mortgages, credit cards, student loans, and other financial products. Enforced by the CFPB."},
    {"jurisdiction": "US", "source": "Colorado Legislature", "title": "Colorado Artificial Intelligence Act",
     "reference_number": "SB 24-205", "effective_date": date(2026, 2, 1), "status": "active",
     "sectors": ["technology", "financial_services", "data_protection"], "url": "https://leg.colorado.gov/bills/sb24-205",
     "summary": "Requires developers and deployers of high-risk AI systems to use reasonable care to avoid algorithmic discrimination. Mandates impact assessments, transparency, and consumer notification."},
    {"jurisdiction": "US", "source": "California Legislature", "title": "California Consumer Privacy Act (CCPA/CPRA)",
     "reference_number": "Cal. Civ. Code 1798.100", "effective_date": date(2020, 1, 1), "status": "active",
     "sectors": ["data_protection", "technology", "financial_services"], "url": "https://oag.ca.gov/privacy/ccpa",
     "summary": "Grants California consumers rights to know, delete, and opt-out of the sale of personal information. CPRA amendments strengthen enforcement with the California Privacy Protection Agency."},
    {"jurisdiction": "US", "source": "OFAC", "title": "OFAC Sanctions Compliance Framework",
     "reference_number": "31 CFR 500-599", "effective_date": date(1950, 12, 17), "status": "active",
     "sectors": ["financial_services", "fintech", "crypto"], "url": "https://ofac.treasury.gov/",
     "summary": "Administers and enforces economic and trade sanctions against targeted foreign countries, terrorists, narcotics traffickers, and WMD proliferators. Requires screening of all transactions."},
    {"jurisdiction": "US", "source": "SEC", "title": "SEC Regulation S-K Disclosure Requirements",
     "reference_number": "17 CFR 229", "effective_date": date(1982, 1, 1), "status": "active",
     "sectors": ["financial_services"], "url": "https://www.sec.gov/divisions/corpfin/ecfrlinks.shtml",
     "summary": "Prescribes requirements for non-financial statement disclosures in SEC filings including business description, risk factors, management discussion, and executive compensation."},
    # UK
    {"jurisdiction": "UK", "source": "Parliament", "title": "Financial Services and Markets Act 2000 (FSMA)",
     "reference_number": "2000 c.8", "effective_date": date(2000, 6, 14), "status": "active",
     "sectors": ["financial_services", "fintech"], "url": "https://www.legislation.gov.uk/ukpga/2000/8",
     "summary": "Primary legislation governing financial services regulation in the UK. Establishes the regulatory framework administered by the FCA and PRA, covering authorization, supervision, and enforcement."},
    {"jurisdiction": "UK", "source": "FCA", "title": "FCA Handbook",
     "reference_number": "FCA 2013/1", "effective_date": date(2013, 4, 1), "status": "active",
     "sectors": ["financial_services", "fintech", "payments"], "url": "https://www.handbook.fca.org.uk/",
     "summary": "Comprehensive regulatory handbook containing rules and guidance for FCA-regulated firms. Covers conduct of business, prudential requirements, systems and controls, and consumer protection."},
    {"jurisdiction": "UK", "source": "ICO", "title": "UK GDPR and Data Protection Act 2018",
     "reference_number": "2018 c.12", "effective_date": date(2018, 5, 25), "status": "active",
     "sectors": ["data_protection", "technology", "financial_services"], "url": "https://www.legislation.gov.uk/ukpga/2018/12",
     "summary": "UK's data protection framework post-Brexit, retaining GDPR standards. Governs processing of personal data, establishes data subject rights, and empowers the ICO as supervisory authority."},
    {"jurisdiction": "UK", "source": "HM Treasury", "title": "Money Laundering Regulations 2017",
     "reference_number": "SI 2017/692", "effective_date": date(2017, 6, 26), "status": "active",
     "sectors": ["financial_services", "fintech", "crypto"], "url": "https://www.legislation.gov.uk/uksi/2017/692",
     "summary": "Implements the EU 4th Anti-Money Laundering Directive in the UK. Requires customer due diligence, ongoing monitoring, suspicious activity reporting, and risk assessments."},
    {"jurisdiction": "UK", "source": "FCA/PRA", "title": "Senior Managers and Certification Regime (SM&CR)",
     "reference_number": "FSMA 2000 Part V", "effective_date": date(2016, 3, 7), "status": "active",
     "sectors": ["financial_services"], "url": "https://www.fca.org.uk/firms/senior-managers-certification-regime",
     "summary": "Accountability framework requiring senior managers to be approved by regulators, with clear statements of responsibilities. Applies criminal liability for reckless management decisions."},
    {"jurisdiction": "UK", "source": "HM Treasury", "title": "Payment Services Regulations 2017",
     "reference_number": "SI 2017/752", "effective_date": date(2018, 1, 13), "status": "active",
     "sectors": ["fintech", "payments", "financial_services"], "url": "https://www.legislation.gov.uk/uksi/2017/752",
     "summary": "UK implementation of PSD2. Regulates payment service providers, establishes authorization requirements, and mandates strong customer authentication for electronic payments."},
    {"jurisdiction": "UK", "source": "Parliament", "title": "Environment Act 2021",
     "reference_number": "2021 c.30", "effective_date": date(2021, 11, 9), "status": "active",
     "sectors": ["mining", "environmental"], "url": "https://www.legislation.gov.uk/ukpga/2021/30",
     "summary": "Sets legally binding environmental targets for air, water, biodiversity, and waste. Establishes the Office for Environmental Protection and mandates environmental impact assessments."},
    {"jurisdiction": "UK", "source": "Parliament", "title": "Data (Use and Access) Act 2025",
     "reference_number": "2025 c.1", "effective_date": date(2026, 1, 1), "status": "active",
     "sectors": ["data_protection", "technology"], "url": "https://www.legislation.gov.uk/ukpga/2025/1",
     "summary": "Reforms UK data protection law post-Brexit. Introduces smart data schemes, updates rules for automated decision-making, and establishes new requirements for AI-driven processing of personal data."},
    # EU
    {"jurisdiction": "EU", "source": "European Parliament", "title": "EU Artificial Intelligence Act",
     "reference_number": "Regulation (EU) 2024/1689", "effective_date": date(2024, 8, 1), "status": "active",
     "sectors": ["technology", "financial_services", "data_protection"], "url": "https://eur-lex.europa.eu/eli/reg/2024/1689",
     "summary": "World's first comprehensive AI regulation. Classifies AI systems by risk level and imposes obligations ranging from transparency requirements to outright bans on unacceptable practices."},
    {"jurisdiction": "EU", "source": "European Parliament", "title": "Digital Operational Resilience Act (DORA)",
     "reference_number": "Regulation (EU) 2022/2554", "effective_date": date(2025, 1, 17), "status": "active",
     "sectors": ["financial_services", "fintech", "payments"], "url": "https://eur-lex.europa.eu/eli/reg/2022/2554",
     "summary": "Establishes uniform requirements for ICT risk management, incident reporting, resilience testing, and third-party risk management across the EU financial sector."},
    {"jurisdiction": "EU", "source": "European Parliament", "title": "Corporate Sustainability Reporting Directive (CSRD)",
     "reference_number": "Directive (EU) 2022/2464", "effective_date": date(2024, 1, 1), "status": "active",
     "sectors": ["financial_services", "mining", "environmental", "technology"], "url": "https://eur-lex.europa.eu/eli/dir/2022/2464",
     "summary": "Expands sustainability reporting obligations to more companies with detailed ESG disclosure requirements. Mandates third-party assurance and alignment with European Sustainability Reporting Standards."},
    {"jurisdiction": "EU", "source": "European Parliament", "title": "Markets in Crypto-Assets Regulation (MiCA)",
     "reference_number": "Regulation (EU) 2023/1114", "effective_date": date(2024, 6, 30), "status": "active",
     "sectors": ["fintech", "crypto", "payments"], "url": "https://eur-lex.europa.eu/eli/reg/2023/1114",
     "summary": "First comprehensive regulatory framework for crypto-assets in the EU. Establishes licensing requirements for CASPs, stablecoin regulations, and market abuse prevention for crypto markets."},
    {"jurisdiction": "EU", "source": "European Parliament", "title": "General Data Protection Regulation (GDPR)",
     "reference_number": "Regulation (EU) 2016/679", "effective_date": date(2018, 5, 25), "status": "active",
     "sectors": ["data_protection", "technology", "financial_services"], "url": "https://eur-lex.europa.eu/eli/reg/2016/679",
     "summary": "Comprehensive data protection regulation establishing rights for data subjects, obligations for data controllers and processors, and enforcement through supervisory authorities with fines up to 4% of global turnover."},
    {"jurisdiction": "EU", "source": "European Parliament", "title": "Payment Services Directive 2 (PSD2)",
     "reference_number": "Directive (EU) 2015/2366", "effective_date": date(2018, 1, 13), "status": "active",
     "sectors": ["financial_services", "fintech", "payments"], "url": "https://eur-lex.europa.eu/eli/dir/2015/2366",
     "summary": "Regulates payment services across the EU, mandating strong customer authentication, open banking APIs, and consumer protection for electronic payments."},
    {"jurisdiction": "EU", "source": "European Parliament", "title": "Anti-Money Laundering Directive 6 (AMLD6)",
     "reference_number": "Directive (EU) 2024/1640", "effective_date": date(2027, 7, 10), "status": "proposed",
     "sectors": ["financial_services", "fintech", "crypto"], "url": "https://eur-lex.europa.eu/eli/dir/2024/1640",
     "summary": "Strengthens EU AML framework with harmonized criminal definitions, expanded predicate offenses, and enhanced due diligence requirements. Creates the new EU Anti-Money Laundering Authority (AMLA)."},
    {"jurisdiction": "EU", "source": "European Parliament", "title": "Capital Requirements Directive VI (CRD VI)",
     "reference_number": "Directive 2024/XXXX", "effective_date": date(2025, 1, 1), "status": "active",
     "sectors": ["financial_services"], "url": "https://eur-lex.europa.eu/eli/dir/2013/36",
     "summary": "Implements Basel III/IV standards in the EU. Sets capital adequacy, stress testing, and governance requirements for credit institutions and investment firms."},
    {"jurisdiction": "EU", "source": "European Parliament", "title": "Sustainable Finance Disclosure Regulation (SFDR)",
     "reference_number": "Regulation (EU) 2019/2088", "effective_date": date(2021, 3, 10), "status": "active",
     "sectors": ["financial_services", "environmental"], "url": "https://eur-lex.europa.eu/eli/reg/2019/2088",
     "summary": "Requires financial market participants to disclose sustainability risks, adverse impacts, and ESG characteristics of financial products. Establishes Article 6, 8, and 9 product classifications."},
    {"jurisdiction": "EU", "source": "European Parliament", "title": "Environmental Liability Directive",
     "reference_number": "Directive 2004/35/EC", "effective_date": date(2007, 4, 30), "status": "active",
     "sectors": ["mining", "environmental"], "url": "https://eur-lex.europa.eu/eli/dir/2004/35",
     "summary": "Establishes the polluter-pays principle for environmental damage. Requires operators to prevent and remediate damage to water, land, and protected species/habitats."},
]

OBLIGATIONS_DATA = [
    # GDPR obligations
    {"reg_title": "General Data Protection Regulation (GDPR)", "title": "Data Protection Impact Assessment (DPIA)",
     "description": "Controllers must conduct a DPIA before processing that is likely to result in a high risk to individuals' rights and freedoms, including systematic monitoring, large-scale processing of sensitive data, or automated decision-making.",
     "obligation_type": "risk_management", "severity": "high", "frequency": "ongoing",
     "deadline_rule": "Before commencing high-risk processing", "applicable_sectors": ["data_protection", "technology", "financial_services"],
     "applicable_entity_types": ["bank", "fintech", "corporation"], "source_section": "Article 35, GDPR", "confidence": 0.95},
    {"reg_title": "General Data Protection Regulation (GDPR)", "title": "Data Breach Notification to Authority",
     "description": "Controllers must notify the supervisory authority of a personal data breach within 72 hours of becoming aware of it, unless the breach is unlikely to result in a risk to individuals' rights and freedoms.",
     "obligation_type": "reporting", "severity": "critical", "frequency": "ongoing",
     "deadline_rule": "Within 72 hours of awareness", "applicable_sectors": ["data_protection", "technology", "financial_services"],
     "applicable_entity_types": ["bank", "fintech", "corporation"], "source_section": "Article 33, GDPR", "confidence": 0.97},
    {"reg_title": "General Data Protection Regulation (GDPR)", "title": "Right to Erasure Compliance",
     "description": "Controllers must erase personal data without undue delay when requested by the data subject, where one of the specified grounds applies (consent withdrawn, data no longer necessary, unlawful processing, etc.).",
     "obligation_type": "conduct", "severity": "high", "frequency": "ongoing",
     "deadline_rule": "Without undue delay upon valid request", "applicable_sectors": ["data_protection", "technology", "financial_services"],
     "applicable_entity_types": ["bank", "fintech", "corporation"], "source_section": "Article 17, GDPR", "confidence": 0.94},
    {"reg_title": "General Data Protection Regulation (GDPR)", "title": "Records of Processing Activities",
     "description": "Controllers and processors must maintain written records of processing activities, including purposes, data categories, recipients, transfers, retention periods, and security measures.",
     "obligation_type": "record_keeping", "severity": "medium", "frequency": "ongoing",
     "deadline_rule": "Maintained continuously and available on request", "applicable_sectors": ["data_protection", "technology", "financial_services"],
     "applicable_entity_types": ["bank", "fintech", "corporation"], "source_section": "Article 30, GDPR", "confidence": 0.96},
    # DORA obligations
    {"reg_title": "Digital Operational Resilience Act (DORA)", "title": "ICT Risk Management Framework",
     "description": "Financial entities must establish a comprehensive ICT risk management framework that includes identification, protection, detection, response, and recovery capabilities for all ICT-related risks.",
     "obligation_type": "risk_management", "severity": "critical", "frequency": "ongoing",
     "deadline_rule": "Ongoing, reviewed annually", "applicable_sectors": ["financial_services", "fintech", "payments"],
     "applicable_entity_types": ["bank", "fintech"], "source_section": "Article 6, DORA", "confidence": 0.93},
    {"reg_title": "Digital Operational Resilience Act (DORA)", "title": "ICT Incident Reporting",
     "description": "Financial entities must report major ICT-related incidents to competent authorities using standardized templates, including initial notification, intermediate report, and final report.",
     "obligation_type": "reporting", "severity": "critical", "frequency": "ongoing",
     "deadline_rule": "Initial report within 4 hours of classification", "applicable_sectors": ["financial_services", "fintech", "payments"],
     "applicable_entity_types": ["bank", "fintech"], "source_section": "Article 19, DORA", "confidence": 0.95},
    {"reg_title": "Digital Operational Resilience Act (DORA)", "title": "Digital Operational Resilience Testing",
     "description": "Financial entities must conduct regular testing of ICT systems including vulnerability assessments, penetration testing, and threat-led penetration testing (TLPT) for significant institutions.",
     "obligation_type": "risk_management", "severity": "high", "frequency": "annual",
     "deadline_rule": "At least annually; TLPT every 3 years", "applicable_sectors": ["financial_services", "fintech"],
     "applicable_entity_types": ["bank", "fintech"], "source_section": "Articles 24-27, DORA", "confidence": 0.92},
    {"reg_title": "Digital Operational Resilience Act (DORA)", "title": "Third-Party ICT Risk Management",
     "description": "Financial entities must identify, assess, monitor, and manage all risks arising from ICT third-party service providers, maintaining a register of all ICT outsourcing arrangements.",
     "obligation_type": "risk_management", "severity": "high", "frequency": "ongoing",
     "deadline_rule": "Ongoing monitoring with annual review", "applicable_sectors": ["financial_services", "fintech"],
     "applicable_entity_types": ["bank", "fintech"], "source_section": "Articles 28-30, DORA", "confidence": 0.91},
    # Dodd-Frank obligations
    {"reg_title": "Dodd-Frank Wall Street Reform and Consumer Protection Act", "title": "Volcker Rule Compliance",
     "description": "Banking entities are prohibited from engaging in proprietary trading and must limit investments in hedge funds and private equity funds. Requires a comprehensive compliance program.",
     "obligation_type": "conduct", "severity": "critical", "frequency": "ongoing",
     "deadline_rule": "Ongoing compliance with annual CEO attestation", "applicable_sectors": ["financial_services"],
     "applicable_entity_types": ["bank"], "source_section": "Section 619, Dodd-Frank", "confidence": 0.94},
    {"reg_title": "Dodd-Frank Wall Street Reform and Consumer Protection Act", "title": "Stress Testing Requirements",
     "description": "Financial companies with $250B+ in assets must conduct annual stress tests prescribed by the Federal Reserve. Companies with $100B-$250B conduct company-run stress tests.",
     "obligation_type": "reporting", "severity": "high", "frequency": "annual",
     "deadline_rule": "Annual submission per Federal Reserve schedule", "applicable_sectors": ["financial_services"],
     "applicable_entity_types": ["bank"], "source_section": "Section 165(i), Dodd-Frank", "confidence": 0.93},
    # EU AI Act obligations
    {"reg_title": "EU Artificial Intelligence Act", "title": "High-Risk AI System Conformity Assessment",
     "description": "Providers of high-risk AI systems must conduct conformity assessments before placing systems on the market, demonstrating compliance with requirements for data quality, transparency, human oversight, accuracy, and robustness.",
     "obligation_type": "risk_management", "severity": "critical", "frequency": "one_time",
     "deadline_rule": "Before market placement; reassess for significant changes", "applicable_sectors": ["technology", "financial_services"],
     "applicable_entity_types": ["corporation", "fintech", "bank"], "source_section": "Article 43, EU AI Act", "confidence": 0.92},
    {"reg_title": "EU Artificial Intelligence Act", "title": "AI System Risk Management",
     "description": "Providers of high-risk AI systems must establish and maintain a risk management system throughout the AI system's lifecycle, including identification, analysis, and mitigation of known and foreseeable risks.",
     "obligation_type": "risk_management", "severity": "high", "frequency": "ongoing",
     "deadline_rule": "Ongoing throughout system lifecycle", "applicable_sectors": ["technology", "financial_services"],
     "applicable_entity_types": ["corporation", "fintech", "bank"], "source_section": "Article 9, EU AI Act", "confidence": 0.91},
    {"reg_title": "EU Artificial Intelligence Act", "title": "Transparency Obligations for AI Systems",
     "description": "Deployers must inform natural persons that they are interacting with an AI system. Providers of generative AI must ensure outputs are marked as artificially generated.",
     "obligation_type": "disclosure", "severity": "medium", "frequency": "ongoing",
     "deadline_rule": "At point of interaction", "applicable_sectors": ["technology", "financial_services"],
     "applicable_entity_types": ["corporation", "fintech", "bank"], "source_section": "Article 52, EU AI Act", "confidence": 0.90},
    # BSA/AML
    {"reg_title": "Bank Secrecy Act (BSA) / Anti-Money Laundering", "title": "Suspicious Activity Reporting (SAR)",
     "description": "Financial institutions must file SARs with FinCEN for transactions involving $5,000+ that the institution knows, suspects, or has reason to suspect involve funds from illegal activity or are designed to evade BSA requirements.",
     "obligation_type": "reporting", "severity": "critical", "frequency": "ongoing",
     "deadline_rule": "Within 30 days of detection (60 days if no suspect identified)", "applicable_sectors": ["financial_services", "fintech", "crypto"],
     "applicable_entity_types": ["bank", "fintech"], "source_section": "31 CFR 1020.320", "confidence": 0.96},
    {"reg_title": "Bank Secrecy Act (BSA) / Anti-Money Laundering", "title": "Customer Due Diligence (CDD)",
     "description": "Financial institutions must establish and maintain written CDD procedures, including identifying and verifying customers, understanding the nature of customer relationships, and conducting ongoing monitoring.",
     "obligation_type": "conduct", "severity": "high", "frequency": "ongoing",
     "deadline_rule": "At account opening and ongoing", "applicable_sectors": ["financial_services", "fintech", "crypto"],
     "applicable_entity_types": ["bank", "fintech"], "source_section": "31 CFR 1010.230", "confidence": 0.95},
    # CSRD
    {"reg_title": "Corporate Sustainability Reporting Directive (CSRD)", "title": "ESG Sustainability Report",
     "description": "Companies in scope must prepare an annual sustainability report covering environmental, social, and governance matters according to European Sustainability Reporting Standards (ESRS), subject to limited assurance.",
     "obligation_type": "reporting", "severity": "high", "frequency": "annual",
     "deadline_rule": "Within management report, same deadline as financial statements", "applicable_sectors": ["financial_services", "mining", "environmental", "technology"],
     "applicable_entity_types": ["corporation", "bank", "mining_company"], "source_section": "Article 19a, CSRD", "confidence": 0.93},
    # MiCA
    {"reg_title": "Markets in Crypto-Assets Regulation (MiCA)", "title": "CASP Authorization",
     "description": "Crypto-asset service providers must obtain authorization from the competent authority of their home member state before providing crypto-asset services. Authorization requires meeting capital, governance, and conduct requirements.",
     "obligation_type": "governance", "severity": "critical", "frequency": "one_time",
     "deadline_rule": "Before commencing services; transitional period until June 2025", "applicable_sectors": ["fintech", "crypto"],
     "applicable_entity_types": ["fintech"], "source_section": "Article 59, MiCA", "confidence": 0.94},
]


async def seed():
    print("Starting RegComply database seed...")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as db:
        # Check if already seeded
        existing = await db.execute(select(Organization).limit(1))
        if existing.scalar_one_or_none():
            print("Database already seeded. Skipping.")
            return

        # 1. Create organizations
        print("Creating organizations...")
        meridian = Organization(name="Meridian Legal Partners", slug="meridian-legal", plan="professional", onboarding_completed=True)
        atlas = Organization(name="Atlas Financial Group", slug="atlas-financial", plan="starter")
        pangaea = Organization(name="Pangaea Mining Ltd", slug="pangaea-mining", plan="starter")
        db.add_all([meridian, atlas, pangaea])
        await db.flush()

        # 2. Create users
        print("Creating users...")
        admin = User(org_id=meridian.id, email="admin@meridian.law", name="Sarah Chen",
                     role="admin", password_hash=hash_password("demo1234"))
        analyst = User(org_id=meridian.id, email="analyst@meridian.law", name="James Okafor",
                       role="analyst", password_hash=hash_password("demo1234"))
        db.add_all([admin, analyst])
        await db.flush()

        # 3. Create entities
        print("Creating entities...")
        entities = [
            Entity(org_id=meridian.id, name="Atlas Financial Group - UK", entity_type="bank",
                   jurisdictions=["UK", "EU"], sectors=["financial_services"]),
            Entity(org_id=meridian.id, name="Atlas Financial Group - US", entity_type="bank",
                   jurisdictions=["US"], sectors=["financial_services"]),
            Entity(org_id=meridian.id, name="NovaPay Technologies", entity_type="fintech",
                   jurisdictions=["US", "UK", "EU"], sectors=["fintech", "payments"]),
            Entity(org_id=meridian.id, name="Pangaea Mining - EU Operations", entity_type="mining_company",
                   jurisdictions=["EU"], sectors=["mining", "environmental"]),
            Entity(org_id=meridian.id, name="DataVault Inc", entity_type="corporation",
                   jurisdictions=["US", "EU"], sectors=["data_protection", "technology"]),
        ]
        db.add_all(entities)
        await db.flush()

        # 4. Create regulations
        print(f"Creating {len(REGULATIONS)} regulations...")
        reg_objects = {}
        for reg_data in REGULATIONS:
            reg = Regulation(**reg_data)
            db.add(reg)
            await db.flush()
            reg_objects[reg.title] = reg

        # 5. Create obligations
        print(f"Creating {len(OBLIGATIONS_DATA)} obligations...")
        obl_objects = []
        for obl_data in OBLIGATIONS_DATA:
            reg_title = obl_data.pop("reg_title")
            reg = reg_objects.get(reg_title)
            if not reg:
                continue
            obl = Obligation(
                regulation_id=reg.id,
                title=obl_data["title"],
                description=obl_data["description"],
                obligation_type=obl_data["obligation_type"],
                severity=obl_data["severity"],
                frequency=obl_data.get("frequency"),
                deadline_rule=obl_data.get("deadline_rule"),
                applicable_sectors=obl_data.get("applicable_sectors", []),
                applicable_entity_types=obl_data.get("applicable_entity_types", []),
                source_section=obl_data.get("source_section"),
                extraction_confidence=obl_data.get("confidence"),
            )
            db.add(obl)
            obl_objects.append(obl)
        await db.flush()

        # 6. Create compliance statuses
        print("Creating compliance statuses...")
        statuses = ["compliant", "non_compliant", "partially_compliant", "in_progress", "not_assessed"]
        today = date.today()

        for entity in entities:
            for obl in obl_objects:
                # Check sector overlap
                has_overlap = bool(set(obl.applicable_sectors) & set(entity.sectors))
                if not has_overlap:
                    continue

                status = random.choice(statuses)
                risk = {"compliant": random.randint(5, 20), "non_compliant": random.randint(70, 95),
                        "partially_compliant": random.randint(40, 65), "in_progress": random.randint(30, 55),
                        "not_assessed": random.randint(40, 70)}.get(status, 50)

                due = today + timedelta(days=random.randint(7, 180)) if obl.frequency != "one_time" else None

                cs = ComplianceStatus(
                    entity_id=entity.id, obligation_id=obl.id,
                    status=status, risk_score=risk, due_date=due,
                    last_assessed=datetime.now(timezone.utc) - timedelta(days=random.randint(1, 30)) if status != "not_assessed" else None,
                )
                db.add(cs)

        await db.flush()

        # 7. Create regulatory changes
        print("Creating regulatory changes...")
        changes = [
            RegulatoryChange(
                regulation_id=reg_objects["EU Artificial Intelligence Act"].id,
                change_type="new", summary="EU AI Act high-risk system obligations enter full application in August 2026. Organizations deploying AI systems in regulated sectors must complete conformity assessments.",
                impact_level="critical", detected_at=datetime.now(timezone.utc) - timedelta(days=5)),
            RegulatoryChange(
                regulation_id=reg_objects["Digital Operational Resilience Act (DORA)"].id,
                change_type="guidance_update", summary="European Supervisory Authorities published final technical standards for ICT incident classification and reporting templates under DORA.",
                impact_level="high", detected_at=datetime.now(timezone.utc) - timedelta(days=12)),
            RegulatoryChange(
                regulation_id=reg_objects["Corporate Sustainability Reporting Directive (CSRD)"].id,
                change_type="amended", summary="EFRAG published sector-specific ESRS standards for mining and extractive industries, expanding reporting requirements for environmental impact disclosure.",
                impact_level="high", detected_at=datetime.now(timezone.utc) - timedelta(days=18)),
            RegulatoryChange(
                regulation_id=reg_objects["Colorado Artificial Intelligence Act"].id,
                change_type="new", summary="Colorado AI Act (SB 24-205) effective February 1, 2026. Requires algorithmic impact assessments for high-risk AI systems used in consequential decisions.",
                impact_level="medium", detected_at=datetime.now(timezone.utc) - timedelta(days=25)),
        ]
        db.add_all(changes)

        # 8. Create alerts
        print("Creating alerts...")
        alerts = [
            Alert(org_id=meridian.id, entity_id=entities[0].id, alert_type="deadline_approaching",
                  title="DORA ICT Risk Framework Review Due", body="Atlas Financial Group - UK has a DORA ICT risk management framework review due in 14 days. Ensure documentation is updated.",
                  severity="high"),
            Alert(org_id=meridian.id, entity_id=entities[2].id, alert_type="deadline_approaching",
                  title="MiCA CASP Authorization Deadline", body="NovaPay Technologies must complete CASP authorization application before the transitional period ends.",
                  severity="critical"),
            Alert(org_id=meridian.id, alert_type="regulatory_change",
                  title="EU AI Act: High-Risk Obligations Active", body="The EU AI Act high-risk system obligations are now in effect. Review all AI systems deployed by your entities for compliance requirements.",
                  severity="critical"),
            Alert(org_id=meridian.id, alert_type="regulatory_change",
                  title="CSRD Mining Standards Published", body="New sector-specific ESRS standards for mining published by EFRAG. Pangaea Mining EU Operations may need updated sustainability reporting.",
                  severity="high"),
            Alert(org_id=meridian.id, entity_id=entities[1].id, alert_type="risk_threshold",
                  title="High Risk Score: Atlas Financial - US", body="Atlas Financial Group - US has a composite risk score of 78/100, exceeding the high-risk threshold. 3 critical obligations are non-compliant.",
                  severity="high"),
            Alert(org_id=meridian.id, alert_type="new_obligation",
                  title="New Obligations Detected: Colorado AI Act", body="4 new obligations extracted from Colorado AI Act (SB 24-205). Auto-assessment identified 2 entities potentially in scope.",
                  severity="medium"),
        ]
        db.add_all(alerts)

        await db.commit()
        print(f"Seed complete! Created:")
        print(f"  - 3 organizations")
        print(f"  - 2 users (admin@meridian.law / demo1234)")
        print(f"  - {len(entities)} entities")
        print(f"  - {len(REGULATIONS)} regulations")
        print(f"  - {len(obl_objects)} obligations")
        print(f"  - Compliance statuses, changes, and alerts")


async def main():
    await seed()


if __name__ == "__main__":
    asyncio.run(main())
