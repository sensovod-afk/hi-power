"""Constants for the HaiPower Cloud / Sandisolar integration."""
import logging
from urllib.parse import urlparse

_LOGGER = logging.getLogger(__name__)
_LOGGED_UNKNOWN_MODELS: set[str] = set()

DOMAIN = "haipower_cloud"

CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_SERVER_URL = "server_url"
CONF_CUSTOM_SERVER_URL = "custom_server_url"
CONF_DSN = "dsn"
CONF_CSN = "csn"
CONF_DEVICE_NAME = "device_name"
CONF_SCAN_INTERVAL = "scan_interval"
DEFAULT_SCAN_INTERVAL = 30

SERVER_OPTION_CUSTOM = "custom"
DEFAULT_SERVER_URL = "https://eu.aohaidigitalpower.com"

SERVER_REGION_CHOICES = {
    "https://eu.aohaidigitalpower.com": "Europe (eu.aohaidigitalpower.com)",
    "https://cloud.aohaidigitalpower.com": "Global / Asia & Africa (cloud.aohaidigitalpower.com)",
    "https://energy.genusinnovation.com": "India - Genus Innovation (energy.genusinnovation.com)",
    SERVER_OPTION_CUSTOM: "Custom Server URL",
}


def resolve_server_url(
    server_choice: str | None, custom_url: str | None = None
) -> tuple[str | None, str | None]:
    """Validate and normalize selected or custom HaiPower Cloud HTTPS base URL."""
    choice = (server_choice or "").strip()
    if choice == SERVER_OPTION_CUSTOM:
        raw = (custom_url or "").strip().rstrip("/")
        if not raw:
            return None, "custom_url_required"
    elif choice in SERVER_REGION_CHOICES:
        return choice, None
    elif choice:
        raw = choice.rstrip("/")
    else:
        return DEFAULT_SERVER_URL, None

    parsed = urlparse(raw)
    if parsed.scheme.lower() != "https" or not parsed.netloc or any(ch.isspace() for ch in raw):
        return None, "invalid_server_url"
    if parsed.path not in ("", "/") or parsed.params or parsed.query or parsed.fragment:
        return None, "invalid_server_url"

    return f"https://{parsed.netloc}", None

CONF_ENTITY_MODE = "entity_mode"

# Model Profiles / Functional Groups
PROFILE_AUTO = "auto"
PROFILE_AO_GSA_PRO = "ao_gsa_pro"
PROFILE_HSC_AH_1P = "hsc_ah_1p"
PROFILE_FSC_HSA_1P = "fsc_hsa_1p"
PROFILE_HUA_3P_LV = "hua_3p_lv"
PROFILE_HTA_3P_HV = "hta_3p_hv"
PROFILE_FSF_COMPACT = "fsf_compact"
PROFILE_READ_ONLY = "read_only"
PROFILE_FULL = "full"
PROFILE_BASIC = "basic"

ENTITY_MODE_FULL = PROFILE_FULL
ENTITY_MODE_BASIC = PROFILE_BASIC

MODEL_PROFILE_CHOICES = {
    PROFILE_AUTO: "Автоопределение модели (рекомендуется)",
    PROFILE_AO_GSA_PRO: "Серия AO-6KSL-G3 / GSA-PRO (1 фаза, 48 В, низковольтная батарея, интеллектуальный счётчик, нагрузка и генератор)",
    PROFILE_HSC_AH_1P: "Серия HSC / AH / FSA (1 фаза, 48 В, два MPPT, датчик и счётчик CT, EPS)",
    PROFILE_FSC_HSA_1P: "Серия FSC / HSA (1 фаза, 48 В, 8–12 кВт)",
    PROFILE_HUA_3P_LV: "Серия HUA (3 фазы, 400 В, низковольтная батарея 48 В)",
    PROFILE_HTA_3P_HV: "Серия HTA / AH-TH (3 фазы, 400 В, высоковольтная батарея 150–800 В)",
    PROFILE_FSF_COMPACT: "Серия FSF (1 фаза, 230 В, компактная система 12/24 В)",
    PROFILE_READ_ONLY: "Режим только чтения (датчики без изменения настроек)",
    PROFILE_FULL: "Полный режим (все сущности без фильтрации по модели)",
    PROFILE_BASIC: "Базовый режим (основные показатели энергии и включение/выключение инвертора)",
}

def get_effective_profile(configured_profile: str, model_str: str) -> str:
    """Resolve effective functional group given configured choice and detected hardware string."""
    if configured_profile not in (PROFILE_AUTO, None, ""):
        return configured_profile

    # Auto-detection from hardware string (e.g. 'AO-6KSL-G3', 'SD-PRO-EU 6.5K', 'HSC-6K1P-BL')
    raw_model = model_str or ""
    m = raw_model.upper()
    # Check Three-Phase High-Voltage first (HTA, KTH, KTHD, -BH)
    if any(k in m for k in ["HTA-", "KTH", "KTHD", "-BH"]):
        return PROFILE_HTA_3P_HV
    elif any(k in m for k in ["HUA-"]):
        return PROFILE_HUA_3P_LV
    elif any(k in m for k in ["FSC-", "HSA-"]):
        return PROFILE_FSC_HSA_1P
    elif any(k in m for k in ["HSC-", "AH-", "FSA-"]):
        return PROFILE_HSC_AH_1P
    elif any(k in m for k in ["FSF-"]):
        return PROFILE_FSF_COMPACT
    elif any(k in m for k in ["AO-", "GSA-", "SD-PRO", "SD-HYM"]):
        return PROFILE_AO_GSA_PRO

    # Safe read-only fallback for unrecognized models so we never write mismatched voltage/register settings
    if raw_model not in _LOGGED_UNKNOWN_MODELS:
        _LOGGED_UNKNOWN_MODELS.add(raw_model)
        _LOGGER.warning(
            "Unrecognized HaiPower inverter model '%s'; falling back to read-only mode "
            "(sensors only, no configuration writes). Please report this model at "
            "https://github.com/usera0519/ha-haipower-cloud/issues",
            raw_model or "Unknown",
        )
    return PROFILE_READ_ONLY


# Power Supply Priority: SOL (Solar/PV Priority), UTI (Utility Priority), SBU (Solar-Battery-Utility Priority)
POWER_PRIORITY_OPTIONS = [
    "SOL (приоритет солнечной энергии)",
    "UTI (приоритет сети)",
    "SBU (солнце — аккумулятор — сеть)",
]
POWER_PRIORITY_TO_VAL = {
    "SOL (приоритет солнечной энергии)": 0,
    "UTI (приоритет сети)": 1,
    "SBU (солнце — аккумулятор — сеть)": 2,
}
VAL_TO_POWER_PRIORITY = {
    0: "SOL (приоритет солнечной энергии)",
    1: "UTI (приоритет сети)",
    2: "SBU (солнце — аккумулятор — сеть)",
}

# Battery Charging Priority: CSO (Solar Priority), SNU (Solar + Utility Hybrid), OSO (Only Solar)
CHARGING_PRIORITY_OPTIONS = [
    "CSO (приоритет солнечной энергии)",
    "SNU (солнце + сеть)",
    "OSO (только солнечная энергия)",
]
CHARGING_PRIORITY_TO_VAL = {
    "CSO (приоритет солнечной энергии)": 0,
    "SNU (солнце + сеть)": 1,
    "OSO (только солнечная энергия)": 2,
}
VAL_TO_CHARGING_PRIORITY = {
    0: "CSO (приоритет солнечной энергии)",
    1: "SNU (солнце + сеть)",
    2: "OSO (только солнечная энергия)",
}

# Grid Input Voltage Range (APL: 90~280V wide, UPS: 170~280V narrow)
AC_INPUT_MODE_OPTIONS = [
    "APL (широкий диапазон 90–280 В)",
    "UPS (узкий диапазон 170–280 В)",
]
AC_INPUT_MODE_TO_VAL = {
    "APL (широкий диапазон 90–280 В)": 0,
    "UPS (узкий диапазон 170–280 В)": 1,
}
VAL_TO_AC_INPUT_MODE = {
    0: "APL (широкий диапазон 90–280 В)",
    1: "UPS (узкий диапазон 170–280 В)",
}

AC_INPUT_OPTIONS = AC_INPUT_MODE_OPTIONS
AC_INPUT_TO_VAL = AC_INPUT_MODE_TO_VAL
VAL_TO_AC_INPUT = VAL_TO_AC_INPUT_MODE

# GEN Port Work Mode
GEN_MODE_OPTIONS = [
    "Генератор",
    "Микроинвертор / вход переменного тока",
    "Выход интеллектуальной нагрузки",
]
GEN_MODE_TO_VAL = {
    "Генератор": 0,
    "Микроинвертор / вход переменного тока": 1,
    "Выход интеллектуальной нагрузки": 2,
}
VAL_TO_GEN_MODE = {
    0: "Генератор",
    1: "Микроинвертор / вход переменного тока",
    2: "Выход интеллектуальной нагрузки",
}

# Inverter Fault Codes mapping (Section 7.1 in manual)
FAULT_CODE_MAP = {
    0: "Норма (неисправностей нет)",
    103: "Слишком высокое смещение постоянного тока инвертора",
    105: "Перегрузка выхода переменного тока в режиме байпаса",
    200: "Слишком низкое выходное напряжение в автономном режиме",
    201: "Слишком высокое выходное напряжение в автономном режиме",
    202: "Короткое замыкание выхода в автономном режиме",
    203: "Перегрузка выхода в автономном режиме",
    204: "Ненормальное смещение постоянной составляющей в автономном режиме",
    301: "Обрыв цепи аккумулятора",
    305: "Перенапряжение аккумулятора",
    306: "Сверхток аккумулятора",
    307: "Ошибка связи с аккумулятором",
    308: "Ошибка BMS",
    400: "Перенапряжение PV",
    403: "Короткое замыкание PV",
    404: "Обратная полярность подключения PV",
    500: "Ненормальное напряжение шины BUS",
    501: "Ошибка измерения напряжения шины BUS",
    502: "Ошибка внутренней связи устройства",
    505: "Ошибка подключения датчика температуры",
    506: "Перегрев устройства",
    507: "Неисправность реле",
    509: "Тайм-аут защиты от обратного тока",
    510: "Несовместимая версия программного обеспечения",
    511: "Неисправность вентилятора",
    513: "Ошибка параллельной работы",
}

# Inverter Warning / Alarm Codes mapping (Section 7.1 in manual)
WARN_CODE_MAP = {
    0: "Норма (предупреждений нет)",
    103: "Электросеть недоступна",
    104: "Напряжение сети вне допустимого диапазона",
    105: "Частота сети вне допустимого диапазона",
    106: "Отсутствует выходное напряжение генератора",
    107: "Напряжение генератора вне допустимого диапазона",
    108: "Частота генератора вне допустимого диапазона",
    302: "Низкий заряд аккумулятора",
    304: "Некорректные данные BMS",
    305: "Предупреждение о низком напряжении аккумулятора",
    502: "Ошибка чтения/записи памяти",
}

# Battery Type mapping
BATTERY_TYPE_MAP = {
    0: "Свинцово-кислотный аккумулятор",
    1: "Литиевый аккумулятор с BMS",
    2: "Литий-ионный аккумулятор (без связи)",
}

# Battery Priority mapping
BATTERY_PRIORITY_MAP = {
    0: "Приоритет нагрузки",
    1: "Приоритет аккумулятора",
    2: "Приоритет электросети",
    3: "Режим продажи электроэнергии",
    4: "Собственное потребление со стороны нагрузки",
    5: "Собственное потребление со стороны CT",
    6: "Излишек со стороны нагрузки в сеть",
    7: "Излишек со стороны CT в сеть",
}

# Running / Operation Mode mapping
OPERATION_MODE_MAP = {
    0: "Приоритет солнечной энергии (SOL)",
    1: "Приоритет электросети (UTI)",
    2: "Приоритет инвертора (SBU)",
    10: "Режим отдачи в сеть",
}
