import pygame
import sys
import os
import traceback
import socket
import threading
import json
from card_types import create_deck, get_card_type
from player import Game, GameState

print('Starting game...')
print('Pygame version:', pygame.version.ver)

# 加载中文字体
def get_chinese_font():
    font_paths = [
        os.path.join(os.environ.get('WINDIR', 'C:\Windows'), 'Fonts', 'simhei.ttf'),
        os.path.join(os.environ.get('WINDIR', 'C:\Windows'), 'Fonts', 'msyh.ttf'),
        os.path.join(os.environ.get('WINDIR', 'C:\Windows'), 'Fonts', 'msyhbd.ttf'),
        os.path.join(os.environ.get('WINDIR', 'C:\Windows'), 'Fonts', 'simsun.ttc'),
    ]
    
    for font_path in font_paths:
        if os.path.exists(font_path):
            return font_path
    return None


class CardSprite:
    def __init__(self, card, x, y, selected=False, chinese_font_path=None):
        self.card = card
        self.x = x
        self.y = y
        self.selected = selected
        self.chinese_font_path = chinese_font_path
        self.width = 60
        self.height = 85
        self.back_color = (200, 200, 200)
        self.front_color = (255, 255, 255)
        
        rank, suit, value = card
        if suit in ['♠', '♥', '♣', '♦']:
            self.text_color = (0, 0, 0) if suit in ['♠', '♣'] else (255, 0, 0)
        else:
            self.text_color = (0, 0, 0)
        
        if rank == 'joker':
            self.text_color = (0, 0, 0)
            self.display_rank = 'joker'
            self.display_suit = ''
        elif rank == 'JOKER':
            self.text_color = (255, 0, 0)
            self.display_rank = 'JOKER'
            self.display_suit = ''
        else:
            self.display_rank = rank
            # 用点替代花色符号
            self.display_suit = '.'

    def draw(self, screen, show_back=False):
        if show_back:
            # 美化牌背面
            pygame.draw.rect(screen, (50, 100, 150), (self.x, self.y, self.width, self.height), border_radius=5)
            pygame.draw.rect(screen, (30, 80, 130), (self.x + 5, self.y + 5, self.width - 10, self.height - 10), border_radius=3)
            # 添加装饰图案
            font = pygame.font.Font(None, 48)
            back_text = font.render('♠♥♣♦', True, (200, 200, 200))
            text_rect = back_text.get_rect(center=(self.x + self.width/2, self.y + self.height/2))
            screen.blit(back_text, text_rect)
        else:
            y_offset = -30 if self.selected else 0
            # 美化牌正面
            pygame.draw.rect(screen, self.front_color, (self.x, self.y + y_offset, self.width, self.height), border_radius=5)
            if self.selected:
                pygame.draw.rect(screen, (255, 200, 100), (self.x, self.y + y_offset, self.width, self.height), 3, border_radius=5)
            else:
                pygame.draw.rect(screen, (0, 0, 0), (self.x, self.y + y_offset, self.width, self.height), 2, border_radius=5)
            # 添加阴影效果
            if self.selected:
                pygame.draw.rect(screen, (255, 200, 100, 80), (self.x + 5, self.y + y_offset + 5, self.width, self.height), border_radius=5)
            
            # 根据牌型调整字体大小
            if self.display_rank in ['joker', 'JOKER']:
                if self.chinese_font_path:
                    font = pygame.font.Font(self.chinese_font_path, 28)  # joker字体小两号
                    small_font = pygame.font.Font(self.chinese_font_path, 20)
                    center_font = pygame.font.Font(self.chinese_font_path, 36)
                else:
                    font = pygame.font.Font(None, 28)
                    small_font = pygame.font.Font(None, 20)
                    center_font = pygame.font.Font(None, 36)
            else:
                if self.chinese_font_path:
                    font = pygame.font.Font(self.chinese_font_path, 36)
                    small_font = pygame.font.Font(self.chinese_font_path, 28)
                    center_font = pygame.font.Font(self.chinese_font_path, 48)
                else:
                    font = pygame.font.Font(None, 36)
                    small_font = pygame.font.Font(None, 28)
                    center_font = pygame.font.Font(None, 48)
            
            rank_text = font.render(self.display_rank, True, self.text_color)
            screen.blit(rank_text, (self.x + 8, self.y + y_offset + 8))
            
            # 显示花色（参考图片样式）
            if self.display_suit:
                # 使用中文字体渲染花色
                if self.chinese_font_path:
                    suit_font = pygame.font.Font(self.chinese_font_path, 24)
                    center_suit_font = pygame.font.Font(self.chinese_font_path, 40)
                else:
                    suit_font = pygame.font.Font(None, 24)
                    center_suit_font = pygame.font.Font(None, 40)
                
                # 直接使用汉字显示花色
                suit_text = suit_font.render(self.display_suit, True, self.text_color)
                # 花色显示在牌值后面
                rank_width = rank_text.get_width()
                screen.blit(suit_text, (self.x + 10 + rank_width, self.y + y_offset + 10))
                
                # 美化中央花色显示
                center_suit = center_suit_font.render(self.display_suit, True, self.text_color)
                text_rect = center_suit.get_rect(center=(self.x + self.width/2, self.y + y_offset + self.height/2))
                screen.blit(center_suit, text_rect)
                
                # 添加角落花色
                corner_suit = suit_font.render(self.display_suit, True, self.text_color)
                screen.blit(corner_suit, (self.x + self.width - 20, self.y + y_offset + self.height - 25))

    def is_clicked(self, pos):
        y_offset = -30 if self.selected else 0
        return self.x <= pos[0] <= self.x + self.width and self.y + y_offset <= pos[1] <= self.y + self.height + y_offset


class GameUI:
    def __init__(self):
        pygame.init()
        self.screen_width = 1200
        self.screen_height = 800
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        pygame.display.set_caption('斗地主')
        self.clock = pygame.time.Clock()
        self.game = Game()
        self.selected_cards = []
        self.card_sprites = []
        self.ai_delay = 0
        self.message = ""
        self.show_dizhu_cards = False
        # 管理员模式相关
        self.admin_mode = False
        self.show_admin_login = False
        self.admin_username = ""
        self.admin_password = ""
        self.admin_username_input = ""
        self.admin_password_input = ""
        self.login_error = ""
        self.admin_input_focus = "username"  # username 或 password
        # 管理员选择的牌
        self.admin_selected_cards = []
        self.show_card_selection = False
        # 房间系统相关
        self.show_room_menu = True  # 显示房间菜单
        self.show_create_room = False  # 显示创建房间界面
        self.show_join_room = False  # 显示加入房间界面
        self.room_id = ""  # 当前房间号
        self.room_players = []  # 房间内玩家
        self.room_input = ""  # 房间号输入
        self.room_error = ""  # 房间错误信息
        # 网络相关
        self.is_server = False  # 是否是服务器
        self.server_socket = None  # 服务器socket
        self.client_socket = None  # 客户端socket
        self.connections = []  # 服务器的客户端连接
        self.player_id = 0  # 玩家ID
        self.server_ip = "127.0.0.1"  # 服务器IP
        self.server_port = 5000  # 服务器端口
        self.running = True  # 网络线程运行标志
        # 加载中文字体
        self.chinese_font_path = get_chinese_font()
        if self.chinese_font_path:
            print(f"已加载中文字体: {self.chinese_font_path}")
        else:
            print("未找到中文字体，使用默认字体")

    def reset_game(self):
        self.game.reset()
        self.selected_cards = []
        self.card_sprites = []
        self.message = ""
        self.show_dizhu_cards = False
        # 重置房间相关状态
        self.room_players = []
        # 管理员模式下，使用管理员选择的牌
        deck = create_deck()
        if self.admin_mode and self.admin_selected_cards:
            # 保留管理员选择的牌
            remaining_cards = [card for card in deck if card not in self.admin_selected_cards]
            import random
            random.shuffle(remaining_cards)
            # 给玩家1（管理员）发选择的牌，并随机补全到17张
            admin_cards = self.admin_selected_cards.copy()
            if len(admin_cards) < 17:
                # 随机从剩余牌中抽取补充牌
                additional_cards = random.sample(remaining_cards, 17 - len(admin_cards))
                admin_cards.extend(additional_cards)
                # 从剩余牌中移除补充的牌
                for card in additional_cards:
                    remaining_cards.remove(card)
            # 分配剩余的牌
            player1_cards = remaining_cards[:17]
            player2_cards = remaining_cards[17:34]
            self.game.dizhu_cards = remaining_cards[34:37]
        else:
            # 普通模式，随机发牌
            self.game.shuffle_and_deal(deck)
            admin_cards = self.game.players[0].hand_cards
            player1_cards = self.game.players[1].hand_cards
            player2_cards = self.game.players[2].hand_cards
        
        # 对所有玩家的牌进行排序，按照牌值大小
        # 定义牌值排序顺序
        rank_order = {'3': 0, '4': 1, '5': 2, '6': 3, '7': 4, '8': 5, '9': 6, '10': 7, 'J': 8, 'Q': 9, 'K': 10, 'A': 11, '2': 12, 'joker': 13, 'JOKER': 14}
        # 排序函数
        def sort_cards(card):
            rank, suit, value = card
            return rank_order.get(rank, 0)
        # 对所有玩家的牌进行排序
        admin_cards.sort(key=sort_cards)
        player1_cards.sort(key=sort_cards)
        player2_cards.sort(key=sort_cards)
        # 更新玩家的牌
        self.game.players[0].hand_cards = admin_cards
        self.game.players[1].hand_cards = player1_cards
        self.game.players[2].hand_cards = player2_cards
        self.game.start_bidding()
        self.update_card_sprites()

    def update_card_sprites(self):
        self.card_sprites = []
        
        player = self.game.players[0]
        start_x = (self.screen_width - len(player.hand_cards) * 35 - 20) // 2
        for i, card in enumerate(player.hand_cards):
            selected = card in self.selected_cards
            sprite = CardSprite(card, start_x + i * 35, self.screen_height - 130, selected, self.chinese_font_path)
            self.card_sprites.append(sprite)

    def draw_player_cards(self, player_index, x, y, show_back=False):
        player = self.game.players[player_index]
        # 管理员模式下，显示其他玩家的牌
        admin_show_back = show_back
        if self.admin_mode and player_index != 0:
            admin_show_back = False
        spacing = 25
        if player_index == 1:
            start_x = x - len(player.hand_cards) * spacing // 2
        else:
            start_x = x - 30
        for i, card in enumerate(player.hand_cards):
            if player_index == 1:
                sprite = CardSprite(card, start_x + i * spacing, y + 20, chinese_font_path=self.chinese_font_path)
            else:
                # 右侧玩家的牌垂直间距更大，方便管理员查看
                sprite = CardSprite(card, start_x, y + i * 35, chinese_font_path=self.chinese_font_path)
            sprite.draw(self.screen, show_back=admin_show_back)

    def draw_last_play(self):
        if self.game.last_play_cards and self.game.last_play_player is not None:
            start_x = (self.screen_width - len(self.game.last_play_cards) * 45) // 2
            for i, card in enumerate(self.game.last_play_cards):
                sprite = CardSprite(card, start_x + i * 45, 370, chinese_font_path=self.chinese_font_path)
                sprite.draw(self.screen)

    def draw_dizhu_cards(self):
        if self.show_dizhu_cards:
            start_x = (self.screen_width - 3 * 70) // 2
            for i, card in enumerate(self.game.dizhu_cards):
                sprite = CardSprite(card, start_x + i * 70, 60, chinese_font_path=self.chinese_font_path)
                sprite.draw(self.screen)

    def draw_ui(self):
        self.screen.fill((255, 182, 193))  # 粉色背景
        
        # 绘制背景装饰
        pygame.draw.rect(self.screen, (255, 105, 180), (0, 0, self.screen_width, 100), border_radius=0)  # 深粉色装饰
        pygame.draw.rect(self.screen, (255, 105, 180), (0, self.screen_height - 100, self.screen_width, 100), border_radius=0)
        
        # 加载中文字体
        if self.chinese_font_path:
            font = pygame.font.Font(self.chinese_font_path, 30)
            title_font = pygame.font.Font(self.chinese_font_path, 48)
        else:
            font = pygame.font.Font(None, 30)
            title_font = pygame.font.Font(None, 48)
        
        # 绘制标题
        title_text = title_font.render("斗地主", True, (255, 215, 0))
        self.screen.blit(title_text, (self.screen_width // 2 - title_text.get_width() // 2, 20))
        
        for i in range(3):
            role_text = ""
            if self.game.players[i].role == 'landlord':
                role_text = "地主"
            elif self.game.players[i].role == 'farmer':
                role_text = "农民"
            
            # 调整玩家信息框位置和大小
            if i == 0:  # 玩家1
                y_pos = self.screen_height - 200
                x_pos = 50
                box_width = 180
                box_height = 120
            elif i == 1:  # AI1 - 移到左上角
                y_pos = 120
                x_pos = 50
                box_width = 180
                box_height = 120
            else:  # AI2
                y_pos = 120
                x_pos = self.screen_width - 200
                box_width = 150
                box_height = 120
            
            # 绘制玩家信息框
            pygame.draw.rect(self.screen, (173, 216, 230), (x_pos - 10, y_pos - 10, box_width, box_height), border_radius=10)  # 浅蓝色背景
            pygame.draw.rect(self.screen, (135, 206, 235), (x_pos - 5, y_pos - 5, box_width - 10, box_height - 10), border_radius=8)  # 稍深的浅蓝色
            
            name_text = font.render(f"玩家{i+1}" if i == 0 else f"AI{i}", True, (0, 0, 0))  # 黑色文字
            self.screen.blit(name_text, (x_pos + 10, y_pos))
            
            if role_text:
                role_color = (255, 165, 0) if role_text == "地主" else (0, 100, 0)  # 橙色和深绿色文字
                role_render = font.render(role_text, True, role_color)
                self.screen.blit(role_render, (x_pos + 10, y_pos + 35))
            
            count_text = font.render(f"剩余: {len(self.game.players[i].hand_cards)}张", True, (0, 0, 0))  # 黑色文字
            self.screen.blit(count_text, (x_pos + 10, y_pos + 70))
            
            # 显示轮到该玩家出牌的标记
            if self.game.state == GameState.PLAYING and self.game.current_player_index == i:
                turn_font = pygame.font.Font(self.chinese_font_path, 24) if self.chinese_font_path else pygame.font.Font(None, 24)
                turn_text = turn_font.render("轮到出牌", True, (0, 0, 0))  # 黑色文字
                turn_rect = turn_text.get_rect(center=(x_pos + box_width // 2, y_pos + box_height - 15))
                pygame.draw.rect(self.screen, (255, 165, 0), turn_rect.inflate(10, 5), border_radius=5)  # 橙色背景
                self.screen.blit(turn_text, turn_rect)
        
        if self.game.state == GameState.PLAYING:
            # 绘制倍数信息
            pygame.draw.rect(self.screen, (100, 100, 100), (self.screen_width // 2 - 80, 10, 160, 40), border_radius=20)
            current_text = font.render(f"倍数: {self.game.multiplier}x", True, (255, 255, 0))
            self.screen.blit(current_text, (self.screen_width // 2 - current_text.get_width() // 2, 15))
            
            # 绘制当前出牌玩家提示
            current_player = self.game.get_current_player()
            if current_player.player_id == 0:
                turn_text = font.render("轮到你出牌！", True, (255, 255, 0))
                self.screen.blit(turn_text, (self.screen_width // 2 - turn_text.get_width() // 2, self.screen_height - 80))
            else:
                turn_text = font.render(f"AI{current_player.player_id} 思考中...", True, (200, 200, 200))
                self.screen.blit(turn_text, (self.screen_width // 2 - turn_text.get_width() // 2, self.screen_height - 80))
        
        if self.message:
            if self.chinese_font_path:
                msg_font = pygame.font.Font(self.chinese_font_path, 48)
            else:
                msg_font = pygame.font.Font(None, 48)
            msg_render = msg_font.render(self.message, True, (255, 255, 0))
            pygame.draw.rect(self.screen, (0, 0, 0, 150), (self.screen_width // 2 - 200, self.screen_height // 2 - 120, 400, 80), border_radius=20)
            self.screen.blit(msg_render, (self.screen_width // 2 - msg_render.get_width() // 2, self.screen_height // 2 - 100))

    def draw_buttons(self):
        if self.chinese_font_path:
            button_font = pygame.font.Font(self.chinese_font_path, 36)
        else:
            button_font = pygame.font.Font(None, 36)
        
        start_rect = None
        bid_rect = None
        no_bid_rect = None
        play_rect = None
        pass_rect = None
        hint_rect = None
        restart_rect = None
        admin_login_rect = None
        admin_submit_rect = None
        admin_cancel_rect = None
        card_select_confirm_rect = None
        card_select_cancel_rect = None
        create_room_rect = None
        join_room_rect = None
        back_rect = None
        confirm_rect = None
        
        # 房间菜单
        if self.show_room_menu:
            # 绘制房间菜单背景
            pygame.draw.rect(self.screen, (0, 0, 0, 200), (0, 0, self.screen_width, self.screen_height))
            pygame.draw.rect(self.screen, (50, 50, 50), (self.screen_width // 2 - 200, self.screen_height // 2 - 150, 400, 300), border_radius=10)
            pygame.draw.rect(self.screen, (100, 100, 100), (self.screen_width // 2 - 190, self.screen_height // 2 - 140, 380, 280), border_radius=8)
            
            title_text = button_font.render("斗地主", True, (255, 255, 255))
            self.screen.blit(title_text, (self.screen_width // 2 - title_text.get_width() // 2, self.screen_height // 2 - 120))
            
            # 创建房间按钮
            create_room_rect = pygame.Rect(self.screen_width // 2 - 150, self.screen_height // 2 - 50, 300, 60)
            pygame.draw.rect(self.screen, (30, 100, 30), (create_room_rect.x + 3, create_room_rect.y + 3, create_room_rect.width, create_room_rect.height), border_radius=10)
            pygame.draw.rect(self.screen, (50, 150, 50), create_room_rect, border_radius=10)
            create_room_text = button_font.render("创建房间", True, (255, 255, 255))
            self.screen.blit(create_room_text, (create_room_rect.centerx - create_room_text.get_width() // 2, create_room_rect.centery - create_room_text.get_height() // 2))
            
            # 加入房间按钮
            join_room_rect = pygame.Rect(self.screen_width // 2 - 150, self.screen_height // 2 + 20, 300, 60)
            pygame.draw.rect(self.screen, (30, 30, 100), (join_room_rect.x + 3, join_room_rect.y + 3, join_room_rect.width, join_room_rect.height), border_radius=10)
            pygame.draw.rect(self.screen, (50, 50, 150), join_room_rect, border_radius=10)
            join_room_text = button_font.render("加入房间", True, (255, 255, 255))
            self.screen.blit(join_room_text, (join_room_rect.centerx - join_room_text.get_width() // 2, join_room_rect.centery - join_room_text.get_height() // 2))
        
        # 创建房间界面
        elif self.show_create_room:
            # 绘制创建房间背景
            pygame.draw.rect(self.screen, (0, 0, 0, 200), (0, 0, self.screen_width, self.screen_height))
            pygame.draw.rect(self.screen, (50, 50, 50), (self.screen_width // 2 - 200, self.screen_height // 2 - 150, 400, 300), border_radius=10)
            pygame.draw.rect(self.screen, (100, 100, 100), (self.screen_width // 2 - 190, self.screen_height // 2 - 140, 380, 280), border_radius=8)
            
            title_text = button_font.render("创建房间", True, (255, 255, 255))
            self.screen.blit(title_text, (self.screen_width // 2 - title_text.get_width() // 2, self.screen_height // 2 - 120))
            
            # 显示房间号
            if self.room_id:
                room_id_font = pygame.font.Font(self.chinese_font_path, 24) if self.chinese_font_path else pygame.font.Font(None, 24)
                room_id_text = room_id_font.render(f"房间号: {self.room_id}", True, (255, 255, 0))
                self.screen.blit(room_id_text, (self.screen_width // 2 - room_id_text.get_width() // 2, self.screen_height // 2 - 50))
            
            # 开始游戏按钮
            confirm_rect = pygame.Rect(self.screen_width // 2 - 100, self.screen_height // 2 + 50, 200, 60)
            pygame.draw.rect(self.screen, (30, 100, 30), (confirm_rect.x + 3, confirm_rect.y + 3, confirm_rect.width, confirm_rect.height), border_radius=10)
            pygame.draw.rect(self.screen, (50, 150, 50), confirm_rect, border_radius=10)
            confirm_text = button_font.render("开始游戏", True, (255, 255, 255))
            self.screen.blit(confirm_text, (confirm_rect.centerx - confirm_text.get_width() // 2, confirm_rect.centery - confirm_text.get_height() // 2))
            
            # 返回按钮
            back_rect = pygame.Rect(self.screen_width // 2 - 100, self.screen_height // 2 + 120, 200, 60)
            pygame.draw.rect(self.screen, (100, 30, 30), (back_rect.x + 3, back_rect.y + 3, back_rect.width, back_rect.height), border_radius=10)
            pygame.draw.rect(self.screen, (150, 50, 50), back_rect, border_radius=10)
            back_text = button_font.render("返回", True, (255, 255, 255))
            self.screen.blit(back_text, (back_rect.centerx - back_text.get_width() // 2, back_rect.centery - back_text.get_height() // 2))
        
        # 加入房间界面
        elif self.show_join_room:
            # 绘制加入房间背景
            pygame.draw.rect(self.screen, (0, 0, 0, 200), (0, 0, self.screen_width, self.screen_height))
            pygame.draw.rect(self.screen, (50, 50, 50), (self.screen_width // 2 - 200, self.screen_height // 2 - 150, 400, 300), border_radius=10)
            pygame.draw.rect(self.screen, (100, 100, 100), (self.screen_width // 2 - 190, self.screen_height // 2 - 140, 380, 280), border_radius=8)
            
            title_text = button_font.render("加入房间", True, (255, 255, 255))
            self.screen.blit(title_text, (self.screen_width // 2 - title_text.get_width() // 2, self.screen_height // 2 - 120))
            
            # 房间号输入框
            pygame.draw.rect(self.screen, (50, 50, 50), (self.screen_width // 2 - 150, self.screen_height // 2 - 50, 300, 40), border_radius=5)
            pygame.draw.rect(self.screen, (255, 255, 255), (self.screen_width // 2 - 145, self.screen_height // 2 - 45, 290, 30), border_radius=3)
            input_font = pygame.font.Font(self.chinese_font_path, 24) if self.chinese_font_path else pygame.font.Font(None, 24)
            input_text = input_font.render(self.room_input, True, (0, 0, 0))
            self.screen.blit(input_text, (self.screen_width // 2 - 140, self.screen_height // 2 - 40))
            input_label = input_font.render("房间号:", True, (255, 255, 255))
            self.screen.blit(input_label, (self.screen_width // 2 - 180, self.screen_height // 2 - 45))
            
            # 错误信息
            if self.room_error:
                error_font = pygame.font.Font(self.chinese_font_path, 18) if self.chinese_font_path else pygame.font.Font(None, 18)
                error_text = error_font.render(self.room_error, True, (255, 0, 0))
                self.screen.blit(error_text, (self.screen_width // 2 - error_text.get_width() // 2, self.screen_height // 2 + 10))
            
            # 确认按钮
            confirm_rect = pygame.Rect(self.screen_width // 2 - 100, self.screen_height // 2 + 50, 200, 60)
            pygame.draw.rect(self.screen, (30, 100, 30), (confirm_rect.x + 3, confirm_rect.y + 3, confirm_rect.width, confirm_rect.height), border_radius=10)
            pygame.draw.rect(self.screen, (50, 150, 50), confirm_rect, border_radius=10)
            confirm_text = button_font.render("加入", True, (255, 255, 255))
            self.screen.blit(confirm_text, (confirm_rect.centerx - confirm_text.get_width() // 2, confirm_rect.centery - confirm_text.get_height() // 2))
            
            # 返回按钮
            back_rect = pygame.Rect(self.screen_width // 2 - 100, self.screen_height // 2 + 120, 200, 60)
            pygame.draw.rect(self.screen, (100, 30, 30), (back_rect.x + 3, back_rect.y + 3, back_rect.width, back_rect.height), border_radius=10)
            pygame.draw.rect(self.screen, (150, 50, 50), back_rect, border_radius=10)
            back_text = button_font.render("返回", True, (255, 255, 255))
            self.screen.blit(back_text, (back_rect.centerx - back_text.get_width() // 2, back_rect.centery - back_text.get_height() // 2))
        
        # 游戏界面
        else:
            # 管理员登录按钮（右上角）
            admin_login_rect = pygame.Rect(self.screen_width - 120, 10, 100, 40)
            pygame.draw.rect(self.screen, (100, 100, 100), (admin_login_rect.x + 2, admin_login_rect.y + 2, admin_login_rect.width, admin_login_rect.height), border_radius=5)
            pygame.draw.rect(self.screen, (150, 150, 150), admin_login_rect, border_radius=5)
            admin_login_text = button_font.render("管理员", True, (255, 255, 255))
            self.screen.blit(admin_login_text, (admin_login_rect.centerx - admin_login_text.get_width() // 2, admin_login_rect.centery - admin_login_text.get_height() // 2))
        
        # 游戏界面元素
        if not self.show_room_menu and not self.show_create_room and not self.show_join_room:
            if self.show_admin_login:
                # 管理员登录界面
                pygame.draw.rect(self.screen, (0, 0, 0, 200), (0, 0, self.screen_width, self.screen_height))
                pygame.draw.rect(self.screen, (50, 50, 50), (self.screen_width // 2 - 200, self.screen_height // 2 - 150, 400, 300), border_radius=10)
                pygame.draw.rect(self.screen, (100, 100, 100), (self.screen_width // 2 - 190, self.screen_height // 2 - 140, 380, 280), border_radius=8)
                
                title_text = button_font.render("管理员登录", True, (255, 255, 255))
                self.screen.blit(title_text, (self.screen_width // 2 - title_text.get_width() // 2, self.screen_height // 2 - 120))
                
                # 用户名输入框
                pygame.draw.rect(self.screen, (50, 50, 50), (self.screen_width // 2 - 150, self.screen_height // 2 - 70, 300, 40), border_radius=5)
                # 输入框焦点效果
                if self.admin_input_focus == "username":
                    pygame.draw.rect(self.screen, (255, 255, 200), (self.screen_width // 2 - 145, self.screen_height // 2 - 65, 290, 30), border_radius=3)
                    pygame.draw.rect(self.screen, (255, 165, 0), (self.screen_width // 2 - 145, self.screen_height // 2 - 65, 290, 30), 2, border_radius=3)
                else:
                    pygame.draw.rect(self.screen, (255, 255, 255), (self.screen_width // 2 - 145, self.screen_height // 2 - 65, 290, 30), border_radius=3)
                username_font = pygame.font.Font(self.chinese_font_path, 24) if self.chinese_font_path else pygame.font.Font(None, 24)
                username_text = username_font.render(self.admin_username_input, True, (0, 0, 0))
                self.screen.blit(username_text, (self.screen_width // 2 - 140, self.screen_height // 2 - 60))
                username_label = username_font.render("用户名:", True, (255, 255, 255))
                self.screen.blit(username_label, (self.screen_width // 2 - 180, self.screen_height // 2 - 65))
                
                # 密码输入框
                pygame.draw.rect(self.screen, (50, 50, 50), (self.screen_width // 2 - 150, self.screen_height // 2 - 20, 300, 40), border_radius=5)
                # 输入框焦点效果
                if self.admin_input_focus == "password":
                    pygame.draw.rect(self.screen, (255, 255, 200), (self.screen_width // 2 - 145, self.screen_height // 2 - 15, 290, 30), border_radius=3)
                    pygame.draw.rect(self.screen, (255, 165, 0), (self.screen_width // 2 - 145, self.screen_height // 2 - 15, 290, 30), 2, border_radius=3)
                else:
                    pygame.draw.rect(self.screen, (255, 255, 255), (self.screen_width // 2 - 145, self.screen_height // 2 - 15, 290, 30), border_radius=3)
                password_text = username_font.render("*" * len(self.admin_password_input), True, (0, 0, 0))
                self.screen.blit(password_text, (self.screen_width // 2 - 140, self.screen_height // 2 - 10))
                password_label = username_font.render("密码:", True, (255, 255, 255))
                self.screen.blit(password_label, (self.screen_width // 2 - 180, self.screen_height // 2 - 15))
                
                # 错误信息
                if self.login_error:
                    error_font = pygame.font.Font(self.chinese_font_path, 18) if self.chinese_font_path else pygame.font.Font(None, 18)
                    error_text = error_font.render(self.login_error, True, (255, 0, 0))
                    self.screen.blit(error_text, (self.screen_width // 2 - error_text.get_width() // 2, self.screen_height // 2 + 20))
                
                # 登录按钮
                admin_submit_rect = pygame.Rect(self.screen_width // 2 - 120, self.screen_height // 2 + 50, 100, 40)
                pygame.draw.rect(self.screen, (30, 100, 30), (admin_submit_rect.x + 2, admin_submit_rect.y + 2, admin_submit_rect.width, admin_submit_rect.height), border_radius=5)
                pygame.draw.rect(self.screen, (50, 150, 50), admin_submit_rect, border_radius=5)
                submit_text = username_font.render("登录", True, (255, 255, 255))
                self.screen.blit(submit_text, (admin_submit_rect.centerx - submit_text.get_width() // 2, admin_submit_rect.centery - submit_text.get_height() // 2))
                
                # 取消按钮
                admin_cancel_rect = pygame.Rect(self.screen_width // 2 + 20, self.screen_height // 2 + 50, 100, 40)
                pygame.draw.rect(self.screen, (100, 30, 30), (admin_cancel_rect.x + 2, admin_cancel_rect.y + 2, admin_cancel_rect.width, admin_cancel_rect.height), border_radius=5)
                pygame.draw.rect(self.screen, (150, 50, 50), admin_cancel_rect, border_radius=5)
                cancel_text = username_font.render("取消", True, (255, 255, 255))
                self.screen.blit(cancel_text, (admin_cancel_rect.centerx - cancel_text.get_width() // 2, admin_cancel_rect.centery - cancel_text.get_height() // 2))
                
            elif self.show_card_selection:
                # 管理员牌选择界面
                pygame.draw.rect(self.screen, (0, 0, 0, 200), (0, 0, self.screen_width, self.screen_height))
                pygame.draw.rect(self.screen, (50, 50, 50), (self.screen_width // 2 - 400, self.screen_height // 2 - 200, 800, 450), border_radius=10)
                pygame.draw.rect(self.screen, (100, 100, 100), (self.screen_width // 2 - 390, self.screen_height // 2 - 190, 780, 430), border_radius=8)
                
                title_text = button_font.render("选择下一局的牌", True, (255, 255, 255))
                self.screen.blit(title_text, (self.screen_width // 2 - title_text.get_width() // 2, self.screen_height // 2 - 170))
                
                # 显示所有牌
                deck = create_deck()
                card_sprites = []
                start_x = self.screen_width // 2 - 350
                start_y = self.screen_height // 2 - 120
                card_width = 50
                card_height = 70
                spacing = 10
                
                for i, card in enumerate(deck):
                    row = i // 13
                    col = i % 13
                    x = start_x + col * (card_width + spacing)
                    y = start_y + row * (card_height + spacing)
                    selected = card in self.admin_selected_cards
                    sprite = CardSprite(card, x, y, selected, self.chinese_font_path)
                    sprite.width = card_width
                    sprite.height = card_height
                    card_sprites.append(sprite)
                    sprite.draw(self.screen)
                
                # 确认按钮
                card_select_confirm_rect = pygame.Rect(self.screen_width // 2 - 120, self.screen_height // 2 + 180, 100, 40)
                pygame.draw.rect(self.screen, (30, 100, 30), (card_select_confirm_rect.x + 2, card_select_confirm_rect.y + 2, card_select_confirm_rect.width, card_select_confirm_rect.height), border_radius=5)
                pygame.draw.rect(self.screen, (50, 150, 50), card_select_confirm_rect, border_radius=5)
                confirm_text = button_font.render("确认", True, (255, 255, 255))
                self.screen.blit(confirm_text, (card_select_confirm_rect.centerx - confirm_text.get_width() // 2, card_select_confirm_rect.centery - confirm_text.get_height() // 2))
                
                # 取消按钮
                card_select_cancel_rect = pygame.Rect(self.screen_width // 2 + 20, self.screen_height // 2 + 180, 100, 40)
                pygame.draw.rect(self.screen, (100, 30, 30), (card_select_cancel_rect.x + 2, card_select_cancel_rect.y + 2, card_select_cancel_rect.width, card_select_cancel_rect.height), border_radius=5)
                pygame.draw.rect(self.screen, (150, 50, 50), card_select_cancel_rect, border_radius=5)
                cancel_text = button_font.render("取消", True, (255, 255, 255))
                self.screen.blit(cancel_text, (card_select_cancel_rect.centerx - cancel_text.get_width() // 2, card_select_cancel_rect.centery - cancel_text.get_height() // 2))
            
            elif self.game.state == GameState.WAITING:
                # 美化开始游戏按钮
                start_rect = pygame.Rect(self.screen_width // 2 - 100, self.screen_height // 2 - 30, 200, 60)
                # 添加按钮阴影
                pygame.draw.rect(self.screen, (30, 100, 30), (start_rect.x + 3, start_rect.y + 3, start_rect.width, start_rect.height), border_radius=10)
                pygame.draw.rect(self.screen, (50, 150, 50), start_rect, border_radius=10)
                start_text = button_font.render("开始游戏", True, (255, 255, 255))
                self.screen.blit(start_text, (self.screen_width // 2 - start_text.get_width() // 2, self.screen_height // 2 - start_text.get_height() // 2))
            
            elif self.game.state == GameState.BIDDING:
                # 管理员模式下，在抢地主时显示底牌
                if self.admin_mode and self.game.current_player_index == 0:
                    self.show_dizhu_cards = True
                
                if self.game.current_player_index == 0:
                    # 美化叫地主按钮
                    bid_rect = pygame.Rect(self.screen_width // 2 - 150, self.screen_height // 2, 120, 50)
                    no_bid_rect = pygame.Rect(self.screen_width // 2 + 30, self.screen_height // 2, 120, 50)
                    
                    # 添加按钮阴影
                    pygame.draw.rect(self.screen, (150, 30, 30), (bid_rect.x + 3, bid_rect.y + 3, bid_rect.width, bid_rect.height), border_radius=10)
                    pygame.draw.rect(self.screen, (200, 50, 50), bid_rect, border_radius=10)
                    
                    pygame.draw.rect(self.screen, (80, 80, 80), (no_bid_rect.x + 3, no_bid_rect.y + 3, no_bid_rect.width, no_bid_rect.height), border_radius=10)
                    pygame.draw.rect(self.screen, (100, 100, 100), no_bid_rect, border_radius=10)
                    
                    bid_text = button_font.render("抢地主", True, (255, 255, 255))
                    no_bid_text = button_font.render("不抢", True, (255, 255, 255))
                    
                    self.screen.blit(bid_text, (bid_rect.centerx - bid_text.get_width() // 2, bid_rect.centery - bid_text.get_height() // 2))
                    self.screen.blit(no_bid_text, (no_bid_rect.centerx - no_bid_text.get_width() // 2, no_bid_rect.centery - no_bid_text.get_height() // 2))
            
            elif self.game.state == GameState.PLAYING:
                if self.game.current_player_index == 0:
                    # 美化出牌按钮
                    play_rect = pygame.Rect(self.screen_width // 2 - 180, self.screen_height - 50, 100, 40)
                    pass_rect = pygame.Rect(self.screen_width // 2 - 60, self.screen_height - 50, 100, 40)
                    hint_rect = pygame.Rect(self.screen_width // 2 + 60, self.screen_height - 50, 100, 40)
                    
                    # 添加按钮阴影
                    pygame.draw.rect(self.screen, (30, 100, 30), (play_rect.x + 2, play_rect.y + 2, play_rect.width, play_rect.height), border_radius=5)
                    pygame.draw.rect(self.screen, (50, 150, 50), play_rect, border_radius=5)
                    
                    pygame.draw.rect(self.screen, (100, 30, 30), (pass_rect.x + 2, pass_rect.y + 2, pass_rect.width, pass_rect.height), border_radius=5)
                    pygame.draw.rect(self.screen, (150, 50, 50), pass_rect, border_radius=5)
                    
                    pygame.draw.rect(self.screen, (30, 30, 100), (hint_rect.x + 2, hint_rect.y + 2, hint_rect.width, hint_rect.height), border_radius=5)
                    pygame.draw.rect(self.screen, (50, 50, 150), hint_rect, border_radius=5)
                    
                    play_text = button_font.render("出牌", True, (255, 255, 255))
                    pass_text = button_font.render("不出", True, (255, 255, 255))
                    hint_text = button_font.render("提示", True, (255, 255, 255))
                    
                    self.screen.blit(play_text, (play_rect.centerx - play_text.get_width() // 2, play_rect.centery - play_text.get_height() // 2))
                    self.screen.blit(pass_text, (pass_rect.centerx - pass_text.get_width() // 2, pass_rect.centery - pass_text.get_height() // 2))
                    self.screen.blit(hint_text, (hint_rect.centerx - hint_text.get_width() // 2, hint_rect.centery - hint_text.get_height() // 2))
            
            elif self.game.state == GameState.GAME_OVER:
                # 美化再来一局按钮
                restart_rect = pygame.Rect(self.screen_width // 2 - 100, self.screen_height // 2 + 50, 200, 60)
                # 添加按钮阴影
                pygame.draw.rect(self.screen, (30, 100, 30), (restart_rect.x + 3, restart_rect.y + 3, restart_rect.width, restart_rect.height), border_radius=10)
                pygame.draw.rect(self.screen, (50, 150, 50), restart_rect, border_radius=10)
                restart_text = button_font.render("再来一局", True, (255, 255, 255))
                self.screen.blit(restart_text, (restart_rect.centerx - restart_text.get_width() // 2, restart_rect.centery - restart_text.get_height() // 2))
                
                # 管理员模式下，显示选择牌按钮
                if self.admin_mode:
                    select_cards_rect = pygame.Rect(self.screen_width // 2 - 100, self.screen_height // 2 + 120, 200, 60)
                    pygame.draw.rect(self.screen, (30, 30, 100), (select_cards_rect.x + 3, select_cards_rect.y + 3, select_cards_rect.width, select_cards_rect.height), border_radius=10)
                    pygame.draw.rect(self.screen, (50, 50, 150), select_cards_rect, border_radius=10)
                    select_cards_text = button_font.render("选择下一局的牌", True, (255, 255, 255))
                    self.screen.blit(select_cards_text, (select_cards_rect.centerx - select_cards_text.get_width() // 2, select_cards_rect.centery - select_cards_text.get_height() // 2))
        
        return start_rect, bid_rect, no_bid_rect, play_rect, pass_rect, hint_rect, restart_rect, admin_login_rect, admin_submit_rect, admin_cancel_rect, card_select_confirm_rect, card_select_cancel_rect, create_room_rect, join_room_rect, back_rect, confirm_rect

    def handle_click(self, pos):
        start_rect, bid_rect, no_bid_rect, play_rect, pass_rect, hint_rect, restart_rect, admin_login_rect, admin_submit_rect, admin_cancel_rect, card_select_confirm_rect, card_select_cancel_rect, create_room_rect, join_room_rect, back_rect, confirm_rect = self.draw_buttons()
        
        # 房间菜单处理
        if self.show_room_menu:
            if create_room_rect and create_room_rect.collidepoint(pos):
                # 创建房间
                import random
                self.room_id = str(random.randint(1000, 9999))  # 生成4位房间号
                self.room_players = ["房主"]  # 添加房主
                # 启动服务器
                self.start_server()
                self.show_room_menu = False
                self.show_create_room = True
            elif join_room_rect and join_room_rect.collidepoint(pos):
                # 加入房间
                self.room_input = ""
                self.room_error = ""
                self.show_room_menu = False
                self.show_join_room = True
            return
        
        # 创建房间界面处理
        elif self.show_create_room:
            if confirm_rect and confirm_rect.collidepoint(pos):
                # 开始游戏
                # 广播游戏开始消息
                if self.is_server:
                    self.broadcast_message({"type": "game_start"})
                self.show_create_room = False
                self.reset_game()
            elif back_rect and back_rect.collidepoint(pos):
                # 返回
                self.cleanup_network()
                self.show_create_room = False
                self.show_room_menu = True
            return
        
        # 加入房间界面处理
        elif self.show_join_room:
            if confirm_rect and confirm_rect.collidepoint(pos):
                # 加入房间
                if len(self.room_input) == 4 and self.room_input.isdigit():
                    # 连接到服务器
                    if self.connect_to_server(self.server_ip, self.server_port):
                        self.room_id = self.room_input
                        self.show_join_room = False
                        # 等待服务器分配玩家ID
                    else:
                        self.room_error = "连接服务器失败"
                else:
                    self.room_error = "请输入有效的4位房间号"
            elif back_rect and back_rect.collidepoint(pos):
                # 返回
                self.cleanup_network()
                self.show_join_room = False
                self.show_room_menu = True
            return
        
        if self.show_admin_login:
            # 处理输入框点击
            username_rect = pygame.Rect(self.screen_width // 2 - 145, self.screen_height // 2 - 65, 290, 30)
            password_rect = pygame.Rect(self.screen_width // 2 - 145, self.screen_height // 2 - 15, 290, 30)
            
            if username_rect.collidepoint(pos):
                # 点击用户名输入框
                self.admin_input_focus = "username"
            elif password_rect.collidepoint(pos):
                # 点击密码输入框
                self.admin_input_focus = "password"
            elif admin_submit_rect and admin_submit_rect.collidepoint(pos):
                # 验证管理员账户密码（这里使用简单的硬编码，实际应用中应该使用更安全的方式）
                if self.admin_username_input == "liangzai" and self.admin_password_input == "guosaishuaige":
                    self.admin_mode = True
                    self.show_admin_login = False
                    self.login_error = ""
                else:
                    self.login_error = "用户名或密码错误"
            elif admin_cancel_rect and admin_cancel_rect.collidepoint(pos):
                self.show_admin_login = False
                self.login_error = ""
            return
        
        elif self.show_card_selection:
            # 处理牌选择
            deck = create_deck()
            card_width = 50
            card_height = 70
            spacing = 10
            start_x = self.screen_width // 2 - 350
            start_y = self.screen_height // 2 - 120
            
            for i, card in enumerate(deck):
                row = i // 13
                col = i % 13
                x = start_x + col * (card_width + spacing)
                y = start_y + row * (card_height + spacing)
                if x <= pos[0] <= x + card_width and y <= pos[1] <= y + card_height:
                    if card in self.admin_selected_cards:
                        self.admin_selected_cards.remove(card)
                    else:
                        # 最多选择17张牌（玩家手牌数量）
                        if len(self.admin_selected_cards) < 17:
                            self.admin_selected_cards.append(card)
                    return
            
            if card_select_confirm_rect and card_select_confirm_rect.collidepoint(pos):
                self.show_card_selection = False
            elif card_select_cancel_rect and card_select_cancel_rect.collidepoint(pos):
                self.show_card_selection = False
                self.admin_selected_cards = []
            return
        
        # 管理员登录按钮
        if admin_login_rect and admin_login_rect.collidepoint(pos):
            self.show_admin_login = True
            self.admin_username_input = ""
            self.admin_password_input = ""
            self.login_error = ""
            return
        
        # 游戏结束时的选择牌按钮
        if self.game.state == GameState.GAME_OVER and self.admin_mode:
            select_cards_rect = pygame.Rect(self.screen_width // 2 - 100, self.screen_height // 2 + 120, 200, 60)
            if select_cards_rect and select_cards_rect.collidepoint(pos):
                self.show_card_selection = True
                return
        
        if self.game.state == GameState.WAITING:
            if start_rect and start_rect.collidepoint(pos):
                self.reset_game()
            return
        
        if self.game.state == GameState.BIDDING:
            if bid_rect and bid_rect.collidepoint(pos):
                self.game.bid(0, True)
                self.show_dizhu_cards = True
                self.update_card_sprites()
            elif no_bid_rect and no_bid_rect.collidepoint(pos):
                self.game.bid(0, False)
            return
        
        if self.game.state == GameState.PLAYING and self.game.current_player_index == 0:
            # 反向遍历牌的精灵，确保上方的牌优先被检查
            for sprite in reversed(self.card_sprites):
                if sprite.is_clicked(pos):
                    if sprite.card in self.selected_cards:
                        self.selected_cards.remove(sprite.card)
                    else:
                        self.selected_cards.append(sprite.card)
                    self.update_card_sprites()
                    return
            
            if play_rect and play_rect.collidepoint(pos):
                if self.selected_cards:
                    type_info = get_card_type(self.selected_cards)
                    if type_info:
                        if self.game.play_turn(0, self.selected_cards):
                            self.selected_cards = []
                            self.update_card_sprites()
                    else:
                        self.message = "牌型不合法！"
            elif pass_rect and pass_rect.collidepoint(pos):
                if self.game.last_play_cards:
                    self.game.play_turn(0, [])
            elif hint_rect and hint_rect.collidepoint(pos):
                self.hint()
            return
        
        if self.game.state == GameState.GAME_OVER:
            if restart_rect and restart_rect.collidepoint(pos):
                self.reset_game()

    def hint(self):
        player = self.game.players[0]
        if not self.game.last_play_cards:
            cards = self.game.find_min_play(player.hand_cards)
        else:
            cards = self.game.find_beating_play(player.hand_cards, self.game.last_play_type)
        
        if cards:
            self.selected_cards = cards
            self.update_card_sprites()
    
    # 网络相关方法
    def start_server(self):
        """启动服务器"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.bind((self.server_ip, self.server_port))
            self.server_socket.listen(2)  # 最多接受2个客户端连接
            self.is_server = True
            self.player_id = 0  # 服务器是玩家0
            print(f"服务器已启动，监听 {self.server_ip}:{self.server_port}")
            
            # 启动服务器线程
            server_thread = threading.Thread(target=self.server_listen, daemon=True)
            server_thread.start()
        except Exception as e:
            print(f"启动服务器失败: {e}")
            self.room_error = "启动服务器失败"
    
    def server_listen(self):
        """服务器监听客户端连接"""
        while self.running:
            try:
                conn, addr = self.server_socket.accept()
                print(f"客户端 {addr} 已连接")
                self.connections.append(conn)
                
                # 启动客户端处理线程
                client_thread = threading.Thread(target=self.handle_client, args=(conn,), daemon=True)
                client_thread.start()
                
                # 发送玩家ID给客户端
                player_id = len(self.connections)
                self.send_message(conn, {"type": "player_id", "player_id": player_id})
                
                # 广播新玩家加入
                self.broadcast_message({"type": "player_join", "player_id": player_id})
            except Exception as e:
                if self.running:
                    print(f"服务器监听错误: {e}")
    
    def handle_client(self, conn):
        """处理客户端消息"""
        while self.running:
            try:
                data = conn.recv(1024)
                if not data:
                    break
                
                message = json.loads(data.decode('utf-8'))
                self.process_message(message, conn)
            except Exception as e:
                if self.running:
                    print(f"处理客户端消息错误: {e}")
                break
        
        # 客户端断开连接
        if conn in self.connections:
            self.connections.remove(conn)
        conn.close()
        print("客户端已断开连接")
    
    def connect_to_server(self, ip, port):
        """连接到服务器"""
        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect((ip, port))
            self.is_server = False
            print(f"已连接到服务器 {ip}:{port}")
            
            # 启动客户端线程
            client_thread = threading.Thread(target=self.client_listen, daemon=True)
            client_thread.start()
        except Exception as e:
            print(f"连接服务器失败: {e}")
            self.room_error = "连接服务器失败"
            return False
        return True
    
    def client_listen(self):
        """客户端监听服务器消息"""
        while self.running:
            try:
                data = self.client_socket.recv(1024)
                if not data:
                    break
                
                message = json.loads(data.decode('utf-8'))
                self.process_message(message)
            except Exception as e:
                if self.running:
                    print(f"客户端监听错误: {e}")
                break
        
        # 服务器断开连接
        if self.client_socket:
            self.client_socket.close()
        print("与服务器断开连接")
    
    def send_message(self, socket, message):
        """发送消息"""
        try:
            data = json.dumps(message).encode('utf-8')
            socket.send(data)
        except Exception as e:
            print(f"发送消息失败: {e}")
    
    def broadcast_message(self, message):
        """广播消息给所有客户端"""
        for conn in self.connections:
            self.send_message(conn, message)
    
    def process_message(self, message, conn=None):
        """处理收到的消息"""
        message_type = message.get("type")
        
        if message_type == "player_id":
            # 客户端收到玩家ID
            self.player_id = message.get("player_id")
            print(f"收到玩家ID: {self.player_id}")
        
        elif message_type == "player_join":
            # 新玩家加入
            player_id = message.get("player_id")
            print(f"玩家 {player_id} 加入游戏")
            self.room_players.append(f"玩家{player_id}")
        
        elif message_type == "game_start":
            # 游戏开始
            print("游戏开始")
            self.show_create_room = False
            self.show_join_room = False
            self.reset_game()
        
        elif message_type == "bid":
            # 抢地主
            player_id = message.get("player_id")
            want_landlord = message.get("want_landlord")
            print(f"玩家 {player_id} {'抢地主' if want_landlord else '不抢'}")
            # 处理抢地主逻辑
        
        elif message_type == "play_cards":
            # 出牌
            player_id = message.get("player_id")
            cards = message.get("cards")
            print(f"玩家 {player_id} 出牌: {cards}")
            # 处理出牌逻辑
    
    def cleanup_network(self):
        """清理网络资源"""
        self.running = False
        
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        
        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass
        
        for conn in self.connections:
            try:
                conn.close()
            except:
                pass

    def run(self):
        try:
            running = True
            while running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.MOUSEBUTTONDOWN:
                        self.handle_click(event.pos)
                    elif event.type == pygame.KEYDOWN:
                        # 处理房间号输入
                        if self.show_join_room:
                            if event.key == pygame.K_BACKSPACE:
                                if len(self.room_input) > 0:
                                    self.room_input = self.room_input[:-1]
                            elif event.key == pygame.K_RETURN:
                                # 提交加入房间
                                if len(self.room_input) == 4 and self.room_input.isdigit():
                                    # 模拟加入房间
                                    self.room_id = self.room_input
                                    self.room_players = ["房主", "玩家2"]  # 模拟已有玩家
                                    self.show_join_room = False
                                    self.reset_game()
                                else:
                                    self.room_error = "请输入有效的4位房间号"
                            else:
                                # 只允许输入数字
                                if event.unicode.isdigit() and len(self.room_input) < 4:
                                    self.room_input += event.unicode
                        # 处理管理员登录界面的键盘输入
                        elif self.show_admin_login:
                            if event.key == pygame.K_BACKSPACE:
                                if self.admin_input_focus == "username" and len(self.admin_username_input) > 0:
                                    self.admin_username_input = self.admin_username_input[:-1]
                                elif self.admin_input_focus == "password" and len(self.admin_password_input) > 0:
                                    self.admin_password_input = self.admin_password_input[:-1]
                            elif event.key == pygame.K_TAB:
                                # 切换输入框
                                if self.admin_input_focus == "username":
                                    self.admin_input_focus = "password"
                                else:
                                    self.admin_input_focus = "username"
                            elif event.key == pygame.K_RETURN:
                                # 提交登录
                                if self.admin_username_input == "靓仔" and self.admin_password_input == "郭赛帅哥":
                                    self.admin_mode = True
                                    self.show_admin_login = False
                                    self.login_error = ""
                                else:
                                    self.login_error = "用户名或密码错误"
                            else:
                                # 处理字符输入
                                if self.admin_input_focus == "username" and len(self.admin_username_input) < 20:
                                    self.admin_username_input += event.unicode
                                elif self.admin_input_focus == "password" and len(self.admin_password_input) < 20:
                                    self.admin_password_input += event.unicode
                
                if self.game.state == GameState.BIDDING:
                    if self.game.current_player_index != 0 and self.ai_delay <= 0:
                        self.ai_delay = 60
                        result = self.game.ai_bid(self.game.current_player_index)
                        if self.game.state == GameState.PLAYING:
                            self.show_dizhu_cards = True
                            self.update_card_sprites()
                    else:
                        self.ai_delay -= 1
                
                if self.game.state == GameState.PLAYING:
                    if self.game.current_player_index != 0 and self.ai_delay <= 0:
                        self.ai_delay = 45
                        self.game.ai_play(self.game.current_player_index)
                        self.update_card_sprites()
                    else:
                        self.ai_delay -= 1
                
                if self.game.state == GameState.GAME_OVER:
                    if self.game.winner == 'landlord':
                        if self.game.landlord_index == 0:
                            self.message = "恭喜你赢了！地主获胜！"
                        else:
                            self.message = "地主获胜！再接再厉！"
                    else:
                        if self.game.landlord_index == 0:
                            self.message = "农民获胜！再接再厉！"
                        else:
                            self.message = "恭喜你赢了！农民获胜！"
                
                self.draw_ui()
                self.draw_dizhu_cards()
                self.draw_last_play()
                self.draw_player_cards(1, self.screen_width // 2, 150, show_back=True)
                self.draw_player_cards(2, self.screen_width - 100, 150, show_back=True)
                
                for sprite in self.card_sprites:
                    sprite.draw(self.screen)
                
                self.draw_buttons()
                pygame.display.flip()
                self.clock.tick(60)
        except Exception as e:
            print('Error occurred:', e)
            traceback.print_exc()
        finally:
            # 清理网络资源
            self.cleanup_network()
            pygame.quit()
            sys.exit()
