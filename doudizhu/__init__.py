"""斗地主游戏核心包。

顶层模块不依赖 pygame，可以单独做规则/引擎测试：
    cards  牌与牌堆
    rules  牌型识别与大小比较
    game   对局状态机
    ai     电脑出牌逻辑
    net    局域网联机（长度前缀的 JSON 协议）
    ui     pygame 界面（只有这里依赖 pygame）
"""

__version__ = "2.1.0"
