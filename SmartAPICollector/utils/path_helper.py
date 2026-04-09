# coding=utf-8
"""
路径和配置工具模块
"""
from __future__ import print_function, absolute_import
import json
import os

# 程序根目录（CSV 文件与程序同级存放）
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_config(config_path=None):
    """从 config.json 加载配置，缺失 key 使用默认值"""
    if config_path is None:
        config_path = os.path.join(BASE_DIR, 'config.json')
    default = {
        'token': '',
        'account_id': '',
        'credit': False,
        'dragon_tiger': False,
        'money_flow': False,
    }
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
        for k, v in default.items():
            if k not in cfg:
                cfg[k] = v
        display = {k: v for k, v in cfg.items() if k not in ('token', '_comment')}
        print(f'已加载配置: {display}')
        return cfg
    except Exception as e:
        print(f'加载 config.json 失败，使用默认配置: {e}')
        return default


def get_output_dir():
    """返回程序根目录（CSV 文件与程序同级存放）"""
    return BASE_DIR
