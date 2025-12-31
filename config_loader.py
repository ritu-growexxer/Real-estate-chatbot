from dataclasses import dataclass
from configparser import ConfigParser

@dataclass
class ADWConfig:
    config_dir: str
    wallet_loc: str
    wallet_pw: str
    dsn: str
    username: str
    password: str


def load_adw_config(path: str = "config.ini") -> ADWConfig:
    parser = ConfigParser()
    parser.read(path)

    return ADWConfig(
        config_dir=parser.get("ADW", "config_dir"),
        wallet_loc=parser.get("ADW", "wallet_loc"),
        wallet_pw=parser.get("ADW", "wallet_pw"),
        dsn=parser.get("ADW", "dsn"),
        username=parser.get("ADW", "USERNAME"),
        password=parser.get("ADW", "PASSWORD"),
    )
