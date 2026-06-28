from pygame import *
import socket
import json
from threading import Thread
import os

# --- ПУГАМЕ НАЛАШТУВАННЯ ---
WIDTH, HEIGHT = 800, 600
init()
mixer.init()
screen = display.set_mode((WIDTH, HEIGHT))
clock = time.Clock()
display.set_caption("Пінг-Понг з кастомізацією")

# --- ШРИФТИ ---
font_win = font.Font(None, 64)
font_main = font.Font(None, 32)
font_menu = font.Font(None, 44)
font_small = font.Font(None, 24)

# --- ЗОБРАЖЕННЯ ТА ТЕКТУРИ ФОНІВ ----
def load_and_scale(path, size):
    try:
        img = image.load(path).convert()
        return transform.scale(img, size)
    except:
        # Резервний колір, якщо картинку не знайдено
        surf = Surface(size)
        surf.fill((20, 20, 30))
        return surf

# Завантажуємо окремі фони для лобі та самої гри
bg_lobby = load_and_scale("menufon.png", (WIDTH, HEIGHT))
bg_game_default = load_and_scale("pinpong-fon.png", (WIDTH, HEIGHT))
background = bg_lobby # Поточний активний фон інтерфейсу

music_loaded = False
try:
    mixer_music.load("pixelFonM.mp3")
    mixer_music.set_volume(0.25) 
    music_loaded = True          
except:
    print("Попередження: Фоновий трек 'pixelFonM.mp3' не знайдено.")

def load_image(path, size):
    try:
        img = image.load(path).convert_alpha()
        return transform.scale(img, size)
    except:
        return None

def load_sound(path):
    try:
        return mixer.Sound(path)
    except:
        return None

# Ресурси скінів
ball_skin_1 = load_image("ball_red.png", (20, 20))
ball_skin_2 = load_image("ball_gold.png", (20, 20))
paddle_skin_1 = load_image("paddle_blue.png", (20, 100))
paddle_skin_2 = load_image("paddle_yellow.png", (20, 100))

hit_wall_sound = load_sound("wall_hit.wav")
hit_platform_sound = load_sound("platform_hit.wav")

# База даних скінів та тем
BACKGROUNDS_TEMPS = {
    "Default Neon": {"img": bg_game_default, "color": None},
    "Cyber Shadow": {"img": None, "color": (15, 12, 22)},
    "Matrix Retro": {"img": None, "color": (5, 25, 10)}
}

SKINS = {
    "ball": {
        "Default": {"color": (255, 255, 255), "img": None, "price": 0},
        "Neon Red": {"color": (255, 50, 50), "img": ball_skin_1, "price": 10},
        "Gold Edition": {"color": (255, 215, 0), "img": ball_skin_2, "price": 25},
        "Matrix Green": {"color": (0, 255, 120), "img": None, "price": 35},
        "Plasma Pink": {"color": (255, 0, 180), "img": None, "price": 50}
    },
    "paddle": {
        "Classic": {"color": (0, 255, 0), "img": None, "price": 0},
        "Cyber Blue": {"color": (0, 150, 255), "img": paddle_skin_1, "price": 15},
        "Volt Yellow": {"color": (200, 255, 0), "img": paddle_skin_2, "price": 20},
        "Carbon Gray": {"color": (70, 75, 85), "img": None, "price": 30},
        "Cyberpunk Gold": {"color": (255, 190, 0), "img": None, "price": 45}
    }
}

# --- СИСТЕМА ПРОФІЛЮ ТА ЗБЕРЕЖЕННЯ ---
PROFILE_FILE = "profile_data.json"
player_data = {
    "nickname": "Гравець",
    "wins": 0,
    "losses": 0,
    "coins": 100,
    "bought_ball_skins": ["Default"],
    "bought_paddle_skins": ["Classic"],
    "active_ball": "Default",
    "active_paddle": "Classic",
    "active_game_bg": "Default Neon"
}

def load_profile():
    global player_data
    if os.path.exists(PROFILE_FILE):
        try:
            with open(PROFILE_FILE, "r", encoding="utf-8") as f:
                player_data.update(json.load(f))
        except Exception as e:
            print(f"Помилка завантаження профілю: {e}")

def save_profile():
    try:
        with open(PROFILE_FILE, "w", encoding="utf-8") as f:
            json.dump(player_data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"Помилка збереження профілю: {e}")

load_profile()

# --- КЛАС КНОПКИ З 3D-ЕФЕКТОМ ТА КРАСОЮ В ЦЕНТРІ ---
class Button:
    def __init__(self, text, x, y, width, height, base_color=(45, 48, 60), hover_color=(65, 75, 100)):
        self.text = text
        self.rect = Rect(x, y, width, height)
        self.base_color = base_color
        self.hover_color = hover_color
        self.current_color = base_color

    def draw(self, surface):
        mouse_pos = mouse.get_pos()
        is_hovered = self.rect.collidepoint(mouse_pos)
        self.current_color = self.hover_color if is_hovered else self.base_color

        # Напівпрозора легка тінь/світіння навколо активної кнопки
        if is_hovered:
            glow_rect = self.rect.inflate(4, 4)
            draw.rect(surface, (120, 160, 255), glow_rect, border_radius=14, width=1)

        # Малюємо основу кнопки із закругленими кутами
        draw.rect(surface, self.current_color, self.rect, border_radius=12)
        
        # Краса в центрі / Ефект бліку (Внутрішній градієнт верхньої половини)
        highlight_rect = Rect(self.rect.x + 2, self.rect.y + 2, self.rect.width - 4, self.rect.height // 2)
        draw.rect(surface, (255, 255, 255, 28), highlight_rect, border_radius=10)
        
        # Контур кнопки
        border_color = (160, 190, 255) if is_hovered else (85, 90, 110)
        draw.rect(surface, border_color, self.rect, width=2, border_radius=12)
        
        # Текст
        txt_surf = font_main.render(self.text, True, (255, 255, 255))
        txt_rect = txt_surf.get_rect(center=self.rect.center)
        surface.blit(txt_surf, txt_rect)

    def handle_event(self, event):
        mouse_pos = mouse.get_pos()
        if self.rect.collidepoint(mouse_pos):
            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                return True
        return False

# --- КНОПКА ВИХОДУ У ВИГЛЯДІ ХРЕСТИКА У КУТКУ ---
class CrossExitButton:
    def __init__(self, x, y, size=35):
        self.rect = Rect(x, y, size, size)
        self.base_color = (190, 45, 45)
        self.hover_color = (240, 60, 60)

    def draw(self, surface):
        is_hover = self.rect.collidepoint(mouse.get_pos())
        color = self.hover_color if is_hover else self.base_color
        
        # Коло-підкладка
        draw.circle(surface, color, self.rect.center, self.rect.width // 2)
        draw.circle(surface, (255, 255, 255), self.rect.center, self.rect.width // 2, width=2)
        
        # Малюємо красиві перпендикулярні лінії хрестика
        cx, cy = self.rect.center
        offset = self.rect.width // 4
        draw.line(surface, (255, 255, 255), (cx - offset, cy - offset), (cx + offset, cy + offset), 3)
        draw.line(surface, (255, 255, 255), (cx + offset, cy - offset), (cx - offset, cy + offset), 3)

    def handle_event(self, event):
        if self.rect.collidepoint(mouse.get_pos()):
            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                return True
        return False

# --- КЛАС КРУГЛОЇ КНОПКИ ---
class CircleButton:
    def __init__(self, text, center_x, center_y, radius, base_color=(40, 40, 60), hover_color=(70, 70, 120)):
        self.text = text
        self.x = center_x
        self.y = center_y
        self.radius = radius
        self.base_color = base_color
        self.hover_color = hover_color
        self.current_color = base_color

    def draw(self, surface):
        mouse_pos = mouse.get_pos()
        is_hover = ((mouse_pos[0] - self.x)**2 + (mouse_pos[1] - self.y)**2) <= self.radius**2
        self.current_color = self.hover_color if is_hover else self.base_color

        draw.circle(surface, self.current_color, (self.x, self.y), self.radius)
        
        # Об'ємний напівблік всередині круглої кнопки
        highlight_surf = Surface((self.radius*2, self.radius), SRCALPHA)
        draw.circle(highlight_surf, (255, 255, 255, 20), (self.radius, self.radius), self.radius)
        surface.blit(highlight_surf, (self.x - self.radius, self.y - self.radius))

        draw.circle(surface, (160, 180, 255) if is_hover else (255, 255, 255), (self.x, self.y), self.radius, 2)
        
        display_text = self.text
        if len(self.text) > 8:
            display_text = self.text[:6] + ".."
            
        txt_surf = font_small.render(display_text, True, (255, 255, 255))
        txt_rect = txt_surf.get_rect(center=(self.x, self.y))
        surface.blit(txt_surf, txt_rect)

    def handle_event(self, event):
        mouse_pos = mouse.get_pos()
        if ((mouse_pos[0] - self.x)**2 + (mouse_pos[1] - self.y)**2) <= self.radius**2:
            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                return True
        return False

# --- ІНТЕРАКТИВНЕ ПОЛЕ ДЛЯ ВВЕДЕННЯ НІКНЕЙМУ ---
class InputField:
    def __init__(self, x, y, width, height, text=""):
        self.rect = Rect(x, y, width, height)
        self.text = text
        self.active = False
        self.color = (40, 45, 60)

    def handle_event(self, event):
        if event.type == MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.active = True
                self.color = (60, 70, 110)
            else:
                self.active = False
                self.color = (40, 45, 60)
        if event.type == KEYDOWN and self.active:
            if event.key == K_BACKSPACE:
                self.text = self.text[:-1]
            elif len(self.text) < 14 and event.unicode.isprintable():
                self.text += event.unicode
            player_data["nickname"] = self.text

    def draw(self, surface):
        draw.rect(surface, self.color, self.rect, border_radius=8)
        border_color = (140, 180, 255) if self.active else (90, 95, 110)
        draw.rect(surface, border_color, self.rect, width=2, border_radius=8)
        txt_surf = font_main.render(self.text, True, (255, 255, 255))
        surface.blit(txt_surf, (self.rect.x + 12, self.rect.y + (self.rect.height - txt_surf.get_height()) // 2))

# --- КЛАС МЕНЮ (ЛАУНЧЕР, МАГАЗИН, ІНВЕНТАР, ПРОФІЛЬ, ЗМІНА ФОНУ) ---
class GameMenu:
    def __init__(self):
        self.state = "MAIN" 
        
        # Кнопки зберегли свої місця згідно з початковою структурою
        self.btn_play = Button("Грати", WIDTH//2 - 100, HEIGHT//2 - 25, 200, 50)
        
        self.btn_shop = CircleButton("Магазин", WIDTH//2 - 130, 70, 40, (215, 165, 0), (255, 215, 0))
        self.btn_inv = CircleButton("Скіни", WIDTH//2 - 40, 70, 40, (30, 140, 30), (50, 190, 50))
        self.btn_profile = CircleButton("Профіль", WIDTH//2 + 40, 70, 40, (30, 80, 150), (50, 120, 220))
        
        # Кнопка швидкого виходу у вигляді хрестика в правому верхньому кутку
        self.btn_cross_exit = CrossExitButton(WIDTH - 55, 20, 35)
        
        self.btn_back = Button("Назад у меню", 20, 20, 180, 40, (80, 40, 40), (120, 60, 60))
        self.btn_bg_panel = Button("Зміна Фону", 20, HEIGHT - 70, 180, 40, (70, 50, 90), (100, 70, 130))
        
        self.input_nickname = InputField(330, 140, 250, 40, player_data["nickname"])
        self.shop_buttons = []
        self.inv_buttons = []
        self.bg_buttons = []

    def draw(self, surface):
        # В лобі завжди малюємо menufon.png
        surface.blit(bg_lobby, (0, 0))
        
        if self.state == "MAIN":
            title = font_win.render("PONG LAUNCHER", True, (255, 255, 255))
            surface.blit(title, title.get_rect(center=(WIDTH//2, HEIGHT//2 - 120)))
            
            # Привітання з поточним нікнеймом
            nick_msg = font_main.render(f"Пілот: {player_data['nickname']}", True, (150, 220, 255))
            surface.blit(nick_msg, nick_msg.get_rect(center=(WIDTH//2, HEIGHT//2 - 75)))
            
            self.btn_play.draw(surface)
            self.btn_shop.draw(surface)
            self.btn_inv.draw(surface)
            self.btn_profile.draw(surface)
            self.btn_bg_panel.draw(surface) # Кнопка для зміни фонів

        elif self.state == "SHOP":
            title = font_menu.render(f"МАГАЗИН (Баланс: {player_data['coins']} 🪙)", True, (255, 215, 0))
            surface.blit(title, (220, 25))
            self.btn_back.draw(surface)
            
            y_offset = 110
            txt = font_main.render("Скіни для м'яча:", True, (160, 200, 255))
            surface.blit(txt, (50, y_offset))
            
            self.shop_buttons = []
            for name, info in SKINS["ball"].items():
                if name != "Default":
                    y_offset += 55
                    status = "Куплено" if name in player_data["bought_ball_skins"] else f"Купити за {info['price']} 🪙"
                    btn = Button(f"{name} — {status}", 80, y_offset, 450, 45, (45, 45, 55), (75, 75, 95))
                    btn.draw(surface)
                    self.shop_buttons.append((btn, "ball", name, info['price']))
                    
            y_offset += 30
            txt2 = font_main.render("Скіни для платформ:", True, (160, 200, 255))
            surface.blit(txt2, (50, y_offset))
            for name, info in SKINS["paddle"].items():
                if name != "Classic":
                    y_offset += 55
                    status = "Куплено" if name in player_data["bought_paddle_skins"] else f"Купити за {info['price']} 🪙"
                    btn = Button(f"{name} — {status}", 80, y_offset, 450, 45, (45, 45, 55), (75, 75, 95))
                    btn.draw(surface)
                    self.shop_buttons.append((btn, "paddle", name, info['price']))

        elif self.state == "INVENTORY":
            title = font_menu.render("ВЛАСНІ СКІНИ", True, (100, 255, 150))
            surface.blit(title, (220, 25))
            self.btn_back.draw(surface)
            
            self.inv_buttons = []
            y_offset = 110
            
            txt = font_main.render("Ваші м'ячі:", True, (200, 255, 200))
            surface.blit(txt, (50, y_offset))
            for name in player_data["bought_ball_skins"]:
                y_offset += 55
                active = " (Активний)" if player_data["active_ball"] == name else ""
                btn = Button(f"{name}{active}", 80, y_offset, 450, 45, (30, 85, 45) if active else (45,50,55))
                btn.draw(surface)
                self.inv_buttons.append((btn, "ball", name))
                
            y_offset += 30
            txt2 = font_main.render("Ваші платформи:", True, (200, 255, 200))
            surface.blit(txt2, (50, y_offset))
            for name in player_data["bought_paddle_skins"]:
                y_offset += 55
                active = " (Активний)" if player_data["active_paddle"] == name else ""
                btn = Button(f"{name}{active}", 80, y_offset, 450, 45, (30, 85, 45) if active else (45,50,55))
                btn.draw(surface)
                self.inv_buttons.append((btn, "paddle", name))

        elif self.state == "PROFILE":
            title = font_menu.render("ПРОФІЛЬ ГРАВЦЯ", True, (100, 180, 255))
            surface.blit(title, (220, 25))
            self.btn_back.draw(surface)
            
            draw.rect(surface, (25, 30, 45), (100, 120, 600, 400), border_radius=15)
            draw.rect(surface, (100, 150, 255), (100, 120, 600, 400), width=3, border_radius=15)
            
            # Поле редагування нікнейму
            lbl = font_main.render("Ваш Нік:", True, (180, 200, 230))
            surface.blit(lbl, (140, 148))
            self.input_nickname.draw(surface)
            
            win_ratio = 0
            total = player_data['wins'] + player_data['losses']
            if total > 0:
                win_ratio = round((player_data['wins'] / total) * 100, 1)

            stats = [
                f"Перемог: {player_data['wins']}",
                f"Поразок: {player_data['losses']}",
                f"Всього ігор: {total}",
                f"Вінрейт: {win_ratio}%",
                f"Баланс: {player_data['coins']} 🪙",
                f"Активний м'яч: {player_data['active_ball']}",
                f"Активна платформа: {player_data['active_paddle']}"
            ]
            
            curr_y = 205
            for stat in stats:
                text_surf = font_main.render(stat, True, (240, 240, 250))
                surface.blit(text_surf, (140, curr_y))
                curr_y += 40

        elif self.state == "BACKGROUNDS":
            title = font_menu.render("ВИБІР ІГРОВОГО ФОНУ", True, (200, 150, 255))
            surface.blit(title, (220, 25))
            self.btn_back.draw(surface)

            self.bg_buttons = []
            y_offset = 160
            for name in BACKGROUNDS_TEMPS.keys():
                active = " (Обрано)" if player_data.get("active_game_bg", "Default Neon") == name else ""
                btn = Button(f"{name}{active}", WIDTH//2 - 200, y_offset, 400, 50, (80, 50, 110) if active else (50, 52, 65))
                btn.draw(surface)
                self.bg_buttons.append((btn, name))
                y_offset += 75

        # Завжди малюємо хрестик в кутку
        self.btn_cross_exit.draw(surface)

    def handle_events(self, event):
        if self.btn_cross_exit.handle_event(event):
            save_profile()
            exit()

        if self.state == "MAIN":
            if self.btn_play.handle_event(event):
                return "PLAY"
            if self.btn_shop.handle_event(event):
                self.state = "SHOP"
            if self.btn_inv.handle_event(event):
                self.state = "INVENTORY"
            if self.btn_profile.handle_event(event):
                self.state = "PROFILE"
            if self.btn_bg_panel.handle_event(event):
                self.state = "BACKGROUNDS"
                
        elif self.state in ["SHOP", "INVENTORY", "PROFILE", "BACKGROUNDS"]:
            if self.btn_back.handle_event(event):
                self.state = "MAIN"
                save_profile()
                
            if self.state == "SHOP":
                for btn, category, name, price in self.shop_buttons:
                    if btn.handle_event(event) and name not in player_data[f"bought_{category}_skins"]:
                        if player_data["coins"] >= price:
                            player_data["coins"] -= price
                            player_data[f"bought_{category}_skins"].append(name)
                            save_profile()
                            
            elif self.state == "INVENTORY":
                for btn, category, name in self.inv_buttons:
                    if btn.handle_event(event):
                        player_data[f"active_{category}"] = name
                        save_profile()

            elif self.state == "BACKGROUNDS":
                for btn, name in self.bg_buttons:
                    if btn.handle_event(event):
                        player_data["active_game_bg"] = name
                        save_profile()

            elif self.state == "PROFILE":
                self.input_nickname.handle_event(event)

        return "MENU"

# --- МЕРЕЖЕВА ЛОГІКА КЛІЄНТА ---
client = None
my_id = None
game_state = {}
buffer = ""
game_over = False

def connect_to_server():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect(('localhost', 8080))
        pid_data = sock.recv(24).decode().strip()
        if not pid_data:
            return None, {}, "", None
        pid = int(pid_data)
        return pid, {}, "", sock
    except Exception as e:
        print(f"Помилка підключення: {e}")
        return None, {}, "", None

def receive():
    global buffer, game_state, game_over, client
    while not game_over and client:
        try:
            data = client.recv(1024).decode()
            if not data:
                break
            buffer += data
            while "\n" in buffer:
                packet, buffer = buffer.split("\n", 1)
                if packet.strip():
                    game_state = json.loads(packet)
        except:
            break

# --- ГОЛОВНИЙ ЦИКЛ ГРИ ---
you_winner = None
app_state = "MENU"
menu_system = GameMenu()

while True:
    events = event.get()
    for e in events:
        if e.type == QUIT:
            save_profile()
            if client:
                client.close()
            exit()
        
        if app_state == "MENU":
            action = menu_system.handle_events(e)
            if action == "PLAY":
                my_id, game_state, buffer, client = connect_to_server()
                if client is not None:
                    game_over = False
                    you_winner = None
                    app_state = "GAME"
                    Thread(target=receive, daemon=True).start()
                    if music_loaded:
                        mixer_music.play(-1) 
                else:
                    print("Помилка: Сервер офлайн або не вдалося з'єднатися!")

    if app_state == "MENU":
        menu_system.draw(screen)
        display.update()
        clock.tick(60)
        continue

    # --- ЕКРАН ГРИ ---
    if game_state and "countdown" in game_state and game_state["countdown"] > 0:
        screen.fill((30, 30, 30))
        countdown_text = font.Font(None, 72).render(str(game_state["countdown"]), True, (255, 255, 255))
        screen.blit(countdown_text, (WIDTH // 2 - 20, HEIGHT // 2 - 30))
        display.update()
        clock.tick(60)
        continue

    if game_state and "winner" in game_state and game_state["winner"] is not None:
        screen.fill((20, 20, 20))
        if you_winner is None:
            if game_state["winner"] == my_id:
                you_winner = True
                player_data["coins"] += 15
                player_data["wins"] += 1
            else:
                you_winner = False
                player_data["losses"] += 1
            save_profile()

        text = "Ти переміг! (+15 🪙)" if you_winner else "Пощастить наступним разом!"
        win_text = font_win.render(text, True, (255, 215, 0) if you_winner else (200, 50, 50))
        text_rect = win_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30))
        screen.blit(win_text, text_rect)

        text_sub = font_main.render('Натисніть M для виходу в Головне Меню', True, (255, 255, 255))
        text_rect_sub = text_sub.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 60))
        screen.blit(text_sub, text_rect_sub)

        keys = key.get_pressed()
        if keys[K_m]:
            game_over = True
            if client:
                client.close()
            client = None
            game_state = {}
            app_state = "MENU"
            if music_loaded:
                mixer_music.stop()

        display.update()
        clock.tick(60)
        continue

    if game_state and 'paddles' in game_state:
        # Відмальовуємо ігровий фон на основі вибору користувача
        selected_bg = player_data.get("active_game_bg", "Default Neon")
        bg_config = BACKGROUNDS_TEMPS.get(selected_bg, BACKGROUNDS_TEMPS["Default Neon"])
        
        if bg_config["img"]:
            screen.blit(bg_config["img"], (0, 0))
        else:
            screen.fill(bg_config["color"])
            # Ретро сітка для краси на кастомних одноколірних фонах
            for x in range(0, WIDTH, 40):
                draw.line(screen, (40, 45, 60), (x, 0), (x, HEIGHT), 1)
            for y in range(0, HEIGHT, 40):
                draw.line(screen, (40, 45, 60), (0, y), (WIDTH, y), 1)

        active_ball_info = SKINS["ball"].get(player_data["active_ball"], SKINS["ball"]["Default"])
        active_paddle_info = SKINS["paddle"].get(player_data["active_paddle"], SKINS["paddle"]["Classic"])

        # Малювання лівої платформи (Гравець 0)
        p1_rect = Rect(20, game_state['paddles'].get('0', 250), 20, 100)
        if my_id == 0 and active_paddle_info["img"]:
            screen.blit(active_paddle_info["img"], p1_rect)
        else:
            draw.rect(screen, active_paddle_info["color"] if my_id == 0 else (0, 255, 0), p1_rect, border_radius=4)

        # Малювання правої платформи (Гравець 1)
        p2_rect = Rect(WIDTH - 40, game_state['paddles'].get('1', 250), 20, 100)
        if my_id == 1 and active_paddle_info["img"]:
            screen.blit(active_paddle_info["img"], p2_rect)
        else:
            draw.rect(screen, active_paddle_info["color"] if my_id == 1 else (255, 0, 255), p2_rect, border_radius=4)

        # Малювання м'яча
        if 'ball' in game_state:
            bx, by = game_state['ball'].get('x', WIDTH//2), game_state['ball'].get('y', HEIGHT//2)
            if active_ball_info["img"]:
                screen.blit(active_ball_info["img"], (bx - 10, by - 10))
            else:
                draw.circle(screen, active_ball_info["color"], (bx, by), 10)
                # Маленьке біле ядро всередині м'яча для краси
                draw.circle(screen, (255, 255, 255), (bx, by), 4)

        # Рахунок гри
        if 'scores' in game_state:
            score_text = font_main.render(f"{game_state['scores'][0]} : {game_state['scores'][1]}", True, (255, 255, 255))
            screen.blit(score_text, (WIDTH // 2 - 25, 20))

        # Звукові події
        if game_state.get('sound_event'):
            if game_state['sound_event'] == 'wall_hit' and hit_wall_sound:
                hit_wall_sound.play()
            if game_state['sound_event'] == 'platform_hit' and hit_platform_sound:
                hit_platform_sound.play()

    else:
        screen.blit(bg_game_default, (0, 0))
        wating_text = font_main.render("Очікування гравців на сервері...", True, (255, 255, 255))
        screen.blit(wating_text, (WIDTH // 2 - 150, HEIGHT // 2))

    display.update()
    clock.tick(60)

    if client and app_state == "GAME" and not game_over:
        keys = key.get_pressed()
        if keys[K_w]:
            try: client.send(b"UP")
            except: pass
        elif keys[K_s]:
            try: client.send(b"DOWN")
            except: pass