"""Settings. Secrets come ONLY from environment variables (GitHub Secrets)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
DATA = ROOT / "data"
SYLLABUS = DATA / "syllabus.json"
SYLLABUS_MD = DATA / "syllabus.md"
PROGRESS = DATA / "progress.json"

CHANNEL_NAME = "Azure Tamizha"


def env(name, default=None, required=False):
    value = os.environ.get(name) or default
    if required and not value:
        raise SystemExit(f"Missing environment variable / GitHub Secret: {name}")
    return value


GEMINI_MODEL = env("GEMINI_MODEL", "gemini-3.5-flash-lite")
TTS_ENGINE = env("TTS_ENGINE", "edge")                  # edge | gemini (GitHub repo variable)
TTS_VOICE = env("TTS_VOICE", "ta-IN-ValluvarNeural")   # edge-tts male Tamil voice
TTS_RATE = env("TTS_RATE", "+40%")                      # natural talking speed (repo variable TTS_RATE)
GEMINI_TTS_MODEL = env("GEMINI_TTS_MODEL", "")          # empty = auto-detect a TTS model
GEMINI_TTS_VOICE = env("GEMINI_TTS_VOICE", "Charon")    # chosen after the TTS test
TTS_STYLE = ("Read this Tamil text aloud like a warm, friendly Tamil college professor "
             "explaining to students in a classroom. Natural spoken pace, clear, with small "
             "pauses at '...'. Text: ")
YT_PRIVACY = env("YT_PRIVACY", "public")
DRY_RUN = env("DRY_RUN", "0") == "1"

# ---- Subscribe outro: a cute child (assets/kids/*.png|jpg) with a child-like voice ----
KIDS_DIR = ROOT / "assets" / "kids"
KID_VOICE = env("KID_VOICE", "ta-IN-PallaviNeural")
KID_PITCH = env("KID_PITCH", "+30Hz")
KID_RATE = env("KID_RATE", "+5%")
OUTRO_TEXT = ("மறக்காம subscribe பண்ணி, bell icon-ஐ அழுத்துங்க... "
              "அப்போதான் next class வந்ததும் உங்களுக்கு தெரியும்! Bye bye!")

# ---- Official Azure architecture icons (downloaded by the workflow, never committed) ----
ICONS_ZIP = ROOT / "assets" / "azure-icons.zip"
ICONS = {   # key Gemini may use -> official icon file name (after "-icon-service-")
    "vm": "Virtual-Machine", "disk": "Disks", "scale-set": "VM-Scale-Sets",
    "availability-set": "Availability-Sets", "image": "Images",
    "storage": "Storage-Accounts", "blob": "Storage-Container", "queue": "Storage-Queue", "table": "Table",
    "vnet": "Virtual-Networks", "nsg": "Network-Security-Groups", "nic": "Network-Interfaces",
    "public-ip": "Public-IP-Addresses", "load-balancer": "Load-Balancers",
    "app-gateway": "Application-Gateways", "vpn-gateway": "Virtual-Network-Gateways",
    "dns": "DNS-Zones", "firewall": "Firewalls", "bastion": "Bastions",
    "sql": "SQL-Database", "cosmos": "Azure-Cosmos-DB",
    "app-service": "App-Services", "function": "Function-Apps", "container": "Container-Instances",
    "aks": "Kubernetes-Services",
    "subscription": "Subscriptions", "resource-group": "Resource-Groups",
    "management-group": "Management-Groups", "policy": "Policy", "advisor": "Advisor",
    "users": "Users", "mfa": "Multi-Factor-Authentication", "key-vault": "Key-Vaults",
    "defender": "Microsoft-Defender-for-Cloud",
    "monitor": "Monitor", "log-analytics": "Log-Analytics-Workspaces", "alerts": "Alerts",
    "backup": "Backup-Vault", "recovery-vault": "Recovery-Services-Vaults",
    "cost": "Cost-Management", "budget": "Cost-Budgets",
    "cloud-shell": "Azure-Cloud-Shell", "browser": "Browser", "mobile": "Mobile",
    "location": "Location", "linux": "Azure-Linux", "devops": "Azure-DevOps",
}

MIN_WORDS, MAX_WORDS = 450, 1100          # narration length per class
MIN_SECONDS, MAX_SECONDS = 180, 900       # final video 3-15 minutes
