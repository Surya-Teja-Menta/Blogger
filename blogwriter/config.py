"""Settings and workflow modes. All secrets come from the environment / .env, never from code."""
import os
from dataclasses import dataclass, field, replace
from typing import List

from dotenv import load_dotenv

load_dotenv()


def _split(value: str) -> List[str]:
    return [v.strip() for v in (value or "").split(",") if v.strip()]


def _on(value: str) -> bool:
    """A yes/no setting: on, true, yes or 1."""
    return str(value).strip().lower() in ("on", "true", "yes", "1")


@dataclass(frozen=True)
class Mode:
    name: str
    perspectives: int      # research angles investigated
    questions: int         # search questions per angle
    chapters: int          # chapters in the long report
    chapter_words: int     # target words per chapter of the documentary report
    blog_words: int        # target blog length
    article_words: int     # target article length
    fetch_pages: int       # pages read in full per research angle
    coverage_pages: int    # pages from OTHER outlets covering the same story, read in full
    facts_per_angle: int   # max verified facts kept per research angle
    gap_rounds: int        # extra rounds that search for what is still unanswered
    gap_queries: int       # searches per gap round
    background: bool = True  # also research Wikipedia background, archive (older) coverage and the other feed items


# chapters = the most documentary sections to write (the report follows a fixed story arc, empty ones are skipped)
MODES = {
    "fast": Mode("fast", 4, 1, 5, 350, 300, 700, 2, 3, 6, 0, 0, False),
    "standard": Mode("standard", 16, 2, 14, 700, 800, 1400, 3, 5, 8, 1, 5),
    "deep": Mode("deep", 19, 3, 16, 900, 1000, 1800, 4, 6, 10, 2, 6),
}
NOMINAL_PAGES = {"fast": 6, "standard": 20, "deep": 30}     # roughly what each mode prints when research is rich


def mode_for_pages(pages: int) -> Mode:
    """A mode sized for a requested page count: the nearest mode's research depth, with its chapter count and
    chapter length scaled so the body has about the right number of words. It is a target, not a promise:
    chapters still shrink to what the verified facts support."""
    name = "fast" if pages <= 3 else "standard" if pages <= 22 else "deep"   # paid orders get real research depth
    base = MODES[name]
    chapters = max(3, min(16, round(pages * 0.7)))
    body = base.chapters * base.chapter_words * pages / NOMINAL_PAGES[name]
    return replace(base, chapters=chapters, chapter_words=max(300, min(1100, round(body / chapters))))


# Groq first: fast, with many keys; a provider without keys is skipped
DEFAULT_PROVIDERS = ("groq", "gemini", "nvidia", "cloudflare", "mistral", "inferaft", "requesty", "agnes", "tokenharbor", "vaaya", "zai", "openrouter", "sambanova", "ollamacloud", "github", "ovh", "kilo", "ollama")


@dataclass(frozen=True)
class Settings:
    newsapi_key: str = ""
    gnews_key: str = ""
    groq_keys: List[str] = field(default_factory=list)
    nvidia_keys: List[str] = field(default_factory=list)
    # tried in order; the fast model first, the slow high-quality one as backup
    nvidia_models: List[str] = field(default_factory=lambda: [
        "nvidia/nemotron-3.5-lightning-30b-a3b"])
    groq_model: str = "openai/gpt-oss-20b"
    # more free OpenAI-compatible providers, each with its own quota (used only when its keys are set)
    gemini_keys: List[str] = field(default_factory=list)       # Google AI Studio
    gemini_model: str = "gemini-flash-lite-latest"   # alias that follows the current Flash-Lite
    cloudflare_accounts: List[str] = field(default_factory=list)    # "account_id:api_token" of each Workers AI account
    cloudflare_model: str = "@cf/openai/gpt-oss-120b"
    vaaya_keys: List[str] = field(default_factory=list)        # vaaya.ai free models (one account only, its terms)
    vaaya_model: str = "openai/gpt-oss-120b:free"
    zai_keys: List[str] = field(default_factory=list)          # z.ai free GLM Flash models
    zai_model: str = "glm-4.7-flash"
    ovh_models: List[str] = field(default_factory=list)        # no key needed; from_env fills these
    ovh_vision_models: List[str] = field(default_factory=list)
    kilo_models: List[str] = field(default_factory=list)
    inferaft_keys: List[str] = field(default_factory=list)     # inferaft.com free DeepSeek Flash, until 2027-03-30
    inferaft_model: str = "deepseek-v4.1-flash"
    requesty_keys: List[str] = field(default_factory=list)
    requesty_model: str = "nvidia/nemotron-3-ultra-550b-a55b"
    agnes_keys: List[str] = field(default_factory=list)        # agnes-ai.com free models
    agnes_model: str = "agnes-3.0-flash"
    tokenharbor_keys: List[str] = field(default_factory=list)  # free routes may keep and train on prompts
    tokenharbor_model: str = "deepseek-v4.1-flash:free"
    mistral_keys: List[str] = field(default_factory=list)
    mistral_model: str = "mistral-small-latest"
    sambanova_keys: List[str] = field(default_factory=list)
    sambanova_model: str = "gpt-oss-120b"
    ollamacloud_keys: List[str] = field(default_factory=list)  # ollama.com's hosted models, not the local Ollama
    ollamacloud_model: str = "gpt-oss:120b"
    openrouter_keys: List[str] = field(default_factory=list)
    openrouter_model: str = "nvidia/nemotron-3.5-lightning:free"
    github_keys: List[str] = field(default_factory=list)       # GitHub Models: a PAT, or GITHUB_TOKEN in Actions
    github_model: str = "openai/gpt-4.1-mini"
    ollama_model: str = "qwen3.5:latest"
    ollama_url: str = "http://localhost:11434"
    ollama_ctx: int = 8192
    max_tokens: int = 4000
    # Order in which LLM providers are tried.
    providers: List[str] = field(default_factory=lambda: list(DEFAULT_PROVIDERS))
    output_dir: str = "output"
    # languages of the video narration: English drives the long video, the others become extra audio tracks
    video_langs: List[str] = field(default_factory=lambda: ["en"])   # add hi,te via VIDEO_LANGS
    channel_name: str = "Adyora"         # the YouTube channel: named in the subscribe card, the outro and its line
    pixabay_key: str = ""                # optional: more free stock footage for the videos
    # step 5: results are emailed over SMTP (587 = STARTTLS, 465 = SSL)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = ""
    mail_to: List[str] = field(default_factory=list)
    # finished files are uploaded to S3-compatible object storage (Cloudflare R2, Backblaze B2, ...)
    s3_endpoint: str = ""
    s3_bucket: str = ""
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_region: str = "auto"
    s3_public_url: str = ""      # public base URL of the bucket (e.g. https://pub-xxxx.r2.dev); else signed links
    # each report is listed as a Gumroad product (a draft unless gumroad_publish is on). Off unless GUMROAD=on
    # (the owner paused selling on 2026-11-13): with it off the key is ignored and nothing is listed
    gumroad_token: str = ""
    gumroad_price: str = "auto"            # "auto" = priced by level and size (pricing.py); or fixed: "<amount> <currency>"
    gumroad_publish: bool = False
    study_notes: bool = True               # a video run also writes the study-notes PDF (STUDY_NOTES=off to skip)
    description_report: bool = False       # DESCRIPTION_REPORT=on: the description links the notes and the sources,
                                           # and the outro says so; off (default): no links, no such line
    # blog / article posting: each platform is used only when its credentials are set
    publish_live: bool = True            # False: save drafts instead of publishing (Telegram is then skipped)
    devto_api_key: str = ""
    hashnode_token: str = ""
    hashnode_publication_id: str = ""
    wordpress_url: str = ""              # https://yoursite.com (needs an Application Password)
    wordpress_user: str = ""
    wordpress_app_password: str = ""
    ghost_url: str = ""
    ghost_admin_key: str = ""            # "id:secret" from Ghost Admin -> Integrations
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    @property
    def email_configured(self) -> bool:
        return bool(self.smtp_host and self.mail_to and (self.mail_from or self.smtp_user))

    @property
    def storage_configured(self) -> bool:
        return bool(self.s3_endpoint and self.s3_bucket and self.s3_access_key and self.s3_secret_key)

    @classmethod
    def from_env(cls) -> "Settings":
        e = os.environ.get
        return cls(
            newsapi_key=e("NEWSAPI_KEY", ""),
            gnews_key=e("GNEWS_KEY", ""),
            groq_keys=_split(e("GROQ_API_KEYS", e("GROQ_API_KEY", ""))),
            nvidia_keys=_split(e("NVIDIA_API_KEYS", e("NVIDIA_API_KEY", ""))),
            nvidia_models=_split(e("NVIDIA_MODELS", "")) or [
                "nvidia/nemotron-3.5-lightning-30b-a3b"],
            groq_model=e("GROQ_MODEL", "openai/gpt-oss-20b"),
            gemini_keys=_split(e("GEMINI_API_KEYS", e("GEMINI_API_KEY", ""))),
            gemini_model=e("GEMINI_MODEL", "") or "gemini-flash-lite-latest",
            cloudflare_accounts=_split(e("CLOUDFLARE_ACCOUNTS", "")),
            cloudflare_model=e("CLOUDFLARE_MODEL", "") or "@cf/openai/gpt-oss-120b",
            vaaya_keys=_split(e("VAAYA_API_KEYS", e("VAAYA_API_KEY", ""))),
            vaaya_model=e("VAAYA_MODEL", "") or "openai/gpt-oss-120b:free",
            zai_keys=_split(e("ZAI_API_KEYS", e("ZAI_API_KEY", ""))),
            zai_model=e("ZAI_MODEL", "") or "glm-4.7-flash",
            ovh_models=_split(e("OVH_MODELS", "gpt-oss-120b,Qwen3.8-27B,gpt-oss-20b")),
            ovh_vision_models=_split(e("OVH_VISION_MODELS", "qwen3-vl-30b-a3b,Qwen2.5-VL-72B-Instruct")),
            kilo_models=_split(e("KILO_MODELS", "nvidia/nemotron-3-ultra-550b-a55b:free,nvidia/nemotron-3.5-lightning:free")),
            inferaft_keys=_split(e("INFERAFT_API_KEYS", e("INFERAFT_API_KEY", ""))),
            inferaft_model=e("INFERAFT_MODEL", "") or "deepseek-v4.1-flash",
            requesty_keys=_split(e("REQUESTY_API_KEYS", e("REQUESTY_API_KEY", ""))),
            requesty_model=e("REQUESTY_MODEL", "") or "nvidia/nemotron-3-ultra-550b-a55b",
            agnes_keys=_split(e("AGNES_API_KEYS", e("AGNES_API_KEY", ""))),
            agnes_model=e("AGNES_MODEL", "") or "agnes-3.0-flash",
            tokenharbor_keys=_split(e("TOKENHARBOR_API_KEYS", e("TOKENHARBOR_API_KEY", ""))),
            tokenharbor_model=e("TOKENHARBOR_MODEL", "") or "deepseek-v4.1-flash:free",
            mistral_keys=_split(e("MISTRAL_API_KEYS", e("MISTRAL_API_KEY", ""))),
            mistral_model=e("MISTRAL_MODEL", "") or "mistral-small-latest",
            sambanova_keys=_split(e("SAMBANOVA_API_KEYS", e("SAMBANOVA_API_KEY", ""))),
            sambanova_model=e("SAMBANOVA_MODEL", "") or "gpt-oss-120b",
            ollamacloud_keys=_split(e("OLLAMACLOUD_API_KEYS", e("OLLAMACLOUD_API_KEY", ""))),
            ollamacloud_model=e("OLLAMACLOUD_MODEL", "") or "gpt-oss:120b",
            openrouter_keys=_split(e("OPENROUTER_API_KEYS", e("OPENROUTER_API_KEY", ""))),
            openrouter_model=e("OPENROUTER_MODEL", "") or "nvidia/nemotron-3.5-lightning:free",
            github_keys=_split(e("GITHUB_MODELS_TOKEN", "")),
            github_model=e("GITHUB_MODEL", "") or "openai/gpt-4.1-mini",
            ollama_model=e("OLLAMA_MODEL", "qwen3.5:latest").removeprefix("ollama/"),
            ollama_url=e("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
            ollama_ctx=int(e("OLLAMA_NUM_CTX", "8192")),
            max_tokens=int(e("MAX_TOKENS", "4000")),
            providers=_split(e("LLM_PROVIDERS", "")) or list(DEFAULT_PROVIDERS),
            output_dir=e("OUTPUT_DIR", "output"),
            video_langs=_split(e("VIDEO_LANGS", "")) or ["en"],
            channel_name=e("CHANNEL_NAME", "") or "Adyora",
            pixabay_key=e("PIXABAY_API_KEY", ""),
            smtp_host=e("SMTP_HOST", ""),
            smtp_port=int(e("SMTP_PORT", "587") or 587),
            smtp_user=e("SMTP_USER", ""),
            smtp_password=e("SMTP_PASSWORD", ""),
            mail_from=e("MAIL_FROM", "") or e("SMTP_USER", ""),
            mail_to=_split(e("MAIL_TO", "")),
            s3_endpoint=e("S3_ENDPOINT", "").rstrip("/"),
            s3_bucket=e("S3_BUCKET", ""),
            s3_access_key=e("S3_ACCESS_KEY_ID", ""),
            s3_secret_key=e("S3_SECRET_ACCESS_KEY", ""),
            s3_region=e("S3_REGION", "auto") or "auto",
            s3_public_url=e("S3_PUBLIC_URL", "").rstrip("/"),
            gumroad_token=e("GUMROAD_ACCESS_TOKEN", "") if _on(e("GUMROAD", "off")) else "",
            gumroad_price=e("GUMROAD_PRICE", "") or "auto",
            gumroad_publish=e("GUMROAD_PUBLISH", "").strip().lower() in ("1", "true", "yes"),
            study_notes=_on(e("STUDY_NOTES", "on")),
            description_report=_on(e("DESCRIPTION_REPORT", "off")),
            publish_live=e("PUBLISH_LIVE", "true").strip().lower() not in ("0", "false", "no"),
            devto_api_key=e("DEVTO_API_KEY", ""),
            hashnode_token=e("HASHNODE_TOKEN", ""),
            hashnode_publication_id=e("HASHNODE_PUBLICATION_ID", ""),
            wordpress_url=e("WORDPRESS_URL", "").rstrip("/"),
            wordpress_user=e("WORDPRESS_USER", ""),
            wordpress_app_password=e("WORDPRESS_APP_PASSWORD", ""),
            ghost_url=e("GHOST_URL", "").rstrip("/"),
            ghost_admin_key=e("GHOST_ADMIN_KEY", ""),
            telegram_bot_token=e("TELEGRAM_BOT_TOKEN", ""),
            telegram_chat_id=e("TELEGRAM_CHAT_ID", ""),
        )
