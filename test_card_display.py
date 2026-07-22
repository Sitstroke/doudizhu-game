import pygame
import sys
import os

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

class TestCardSprite:
    def __init__(self, card, x, y, chinese_font_path=None):
        self.card = card
        self.x = x
        self.y = y
        self.chinese_font_path = chinese_font_path
        self.width = 70
        self.height = 100
        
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
            # 使用汉字表示花色
            suit_map = {
                '♠': '桃',  # 黑桃
                '♥': '桃',  # 红桃
                '♣': '梅',  # 梅花
                '♦': '方'   # 方块
            }
            self.display_suit = suit_map.get(suit, suit)

    def draw(self, screen):
        # 绘制牌面
        pygame.draw.rect(screen, (255, 255, 255), (self.x, self.y, self.width, self.height), border_radius=5)
        pygame.draw.rect(screen, (0, 0, 0), (self.x, self.y, self.width, self.height), 2, border_radius=5)
        
        # 加载字体
        if self.chinese_font_path:
            font = pygame.font.Font(self.chinese_font_path, 36)
            suit_font = pygame.font.Font(self.chinese_font_path, 24)
            center_suit_font = pygame.font.Font(self.chinese_font_path, 40)
        else:
            font = pygame.font.Font(None, 36)
            suit_font = pygame.font.Font(None, 24)
            center_suit_font = pygame.font.Font(None, 40)
        
        # 绘制牌值
        rank_text = font.render(self.display_rank, True, self.text_color)
        screen.blit(rank_text, (self.x + 8, self.y + 8))
        
        # 绘制花色
        if self.display_suit:
            # 左上角花色
            suit_text = suit_font.render(self.display_suit, True, self.text_color)
            rank_width = rank_text.get_width()
            screen.blit(suit_text, (self.x + 10 + rank_width, self.y + 10))
            
            # 中央花色
            center_suit = center_suit_font.render(self.display_suit, True, self.text_color)
            text_rect = center_suit.get_rect(center=(self.x + self.width/2, self.y + self.height/2))
            screen.blit(center_suit, text_rect)
            
            # 右下角花色
            corner_suit = suit_font.render(self.display_suit, True, self.text_color)
            screen.blit(corner_suit, (self.x + self.width - 20, self.y + self.height - 25))

# 测试函数
def test_card_display():
    print('Starting test...')
    print('Pygame version:', pygame.version.ver)
    
    # 初始化pygame
    pygame.init()
    
    # 创建测试窗口
    screen = pygame.display.set_mode((800, 600))
    pygame.display.set_caption('Card Display Test')
    
    # 获取中文字体
    chinese_font_path = get_chinese_font()
    print('Chinese font path:', chinese_font_path)
    
    # 创建测试卡片
    test_cards = [
        ('A', '♠', 14),  # 黑桃A
        ('A', '♥', 14),  # 红桃A
        ('A', '♣', 14),  # 梅花A
        ('A', '♦', 14),  # 方块A
        ('J', '♠', 11),  # 黑桃J
        ('Q', '♥', 12),  # 红桃Q
        ('K', '♣', 13),  # 梅花K
        ('10', '♦', 10), # 方块10
    ]
    
    # 创建卡片精灵
    card_sprites = []
    for i, card in enumerate(test_cards):
        x = 50 + (i % 4) * 100
        y = 50 + (i // 4) * 150
        sprite = TestCardSprite(card, x, y, chinese_font_path)
        card_sprites.append(sprite)
    
    # 测试循环
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        
        # 填充背景
        screen.fill((34, 139, 34))
        
        # 绘制卡片
        for sprite in card_sprites:
            sprite.draw(screen)
        
        # 更新显示
        pygame.display.flip()
    
    # 退出
    pygame.quit()
    print('Test completed.')

if __name__ == '__main__':
    test_card_display()