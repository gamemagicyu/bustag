import logging
import os
import sys
import configparser
import pytz
from datetime import datetime
from typing import Dict, Any, Optional

logger = logging.getLogger('bustag')

DATA_PATH = 'data/'
CONFIG_FILE = 'config.ini'
MODEL_PATH = 'model/'
APP_CONFIG: Dict[str, Any] = {}


def get_cwd() -> str:
    """Get the current working directory.
    
    Returns:
        str: The current working directory path.
    """
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.getcwd()


def setup_logging(level: int = logging.DEBUG) -> None:
    """Setup logging configuration.
    
    Args:
        level: Logging level (default: DEBUG).
    """
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(level)


def get_data_path(file: str) -> str:
    """Get the full path for a data file.
    
    Args:
        file: The filename to get the path for.
        
    Returns:
        str: The full path to the data file.
    """
    cwd = get_cwd()
    return os.path.join(cwd, DATA_PATH, file)


def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """Load configuration from config.ini file.
    
    Args:
        config_path: Optional custom path to config file.
        
    Returns:
        Dict[str, Any]: The loaded configuration dictionary.
    """
    if config_path is None:
        config_path = get_data_path(CONFIG_FILE)
    
    conf = configparser.ConfigParser()
    conf.read(config_path)
    
    for section in conf.sections():
        for key in conf.options(section):
            value = conf.get(section, key)
            config_key = f"{section}.{key}".lower()
            APP_CONFIG[config_key] = value
    
    return APP_CONFIG


def format_datetime(dt: datetime) -> str:
    """Format datetime to string.
    
    Args:
        dt: Datetime object to format.
        
    Returns:
        str: Formatted datetime string.
    """
    return dt.strftime('%Y-%m-%d %H:%M:%S')


def to_localtime(utc_dt: datetime) -> str:
    """Convert UTC datetime to local time (Asia/Shanghai).
    
    Args:
        utc_dt: UTC datetime object.
        
    Returns:
        str: Localized datetime string.
    """
    local_tz = pytz.timezone('Asia/Shanghai')
    local_dt = utc_dt.replace(tzinfo=pytz.utc).astimezone(local_tz)
    local_dt = local_tz.normalize(local_dt)
    return local_dt.strftime('%Y-%m-%d %H:%M:%S')


def check_model_folder() -> None:
    """Create model folder if it doesn't exist."""
    model_path = os.path.join(DATA_PATH, MODEL_PATH)
    if not os.path.exists(model_path):
        logger.info('Created model folder')
        os.makedirs(model_path, exist_ok=True)


def init() -> None:
    """Initialize the utility module."""
    print(f'CWD: {get_cwd()}')
    setup_logging()
    load_config()
    check_model_folder()
