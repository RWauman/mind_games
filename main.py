import random
import tkinter as tk
from tkinter import messagebox
from tkinter import ttk
import os
import sys
import platform
import pygame
import csv
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# Detect if running on macOS
IS_MACOS = platform.system() == 'Darwin'

# Get the correct base path (works for both script and frozen exe)
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
    DATA_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(__file__)
    DATA_DIR = BASE_DIR

# Initialize pygame mixer
pygame.mixer.init()

# Load sounds from bundle
SOUNDS_DIR = os.path.join(BASE_DIR, 'sounds')
CORRECT_SOUND = os.path.join(SOUNDS_DIR, 'correct.mp3')
WRONG_SOUND = os.path.join(SOUNDS_DIR, 'wrong.mp3')
PERFECT_SOUND = os.path.join(SOUNDS_DIR, 'perfect.mp3')
FAIL_SOUND = os.path.join(SOUNDS_DIR, 'fail.mp3')

# Game log goes next to the executable (writable location)
GAME_LOG_FILE = os.path.join(DATA_DIR, 'game_history.csv')

ARROWS = {
    'Noir':{
        'Gauche Haut': 'U002B09',  # ⬉ North West Black Arrow
        'Droite Haut': 'U002B08',  # ⬈ North East Black Arrow
        'Droite Bas': 'U002B0A',   # ⬊ South East Black Arrow
        'Gauche Bas': 'U002B0B',   # ⬋ South West Black Arrow
    }
    , 'Blanc': {
        'Gauche Haut': 'U002B01',
        'Droite Haut': 'U002B00',
        'Droite Bas': 'U002B02',
        'Gauche Bas': 'U002B03',
    }
}

def generate_arrows_combo() -> tuple:
    colors = tuple(ARROWS.keys())
    directions = tuple(ARROWS['Noir'].keys())

    selected_color = (random.choice(colors), random.choice(colors))

    selected_direction = (random.choice(directions), random.choice(directions))

    if random.randint(0, 1) == 0:
        return (selected_color, selected_direction)
    return (selected_direction, selected_color)

def get_text(combo: tuple) -> str:
    first, second = combo

    text = ''
    if random.randint(0, 1) == 0:
        text += f'{first[0]} AU DESSUS {first[1]}'
    else:
        text += f'{first[1]} EN DESSOUS {first[0]}'

    text += '\n'

    if random.randint(0, 1) == 0:
        text += f'{second[0]} AU DESSUS {second[1]}'
    else:
        text += f'{second[1]} EN DESSOUS {second[0]}'       

    return text

def get_arrow(combo: tuple) -> str:
    first, second = combo

    if first[0] in ('Noir', 'Blanc'):
        colors = first
        directions = second
    else:
        colors = second
        directions = first


    first_arrow = ARROWS[colors[0]][directions[0]]
    second_arrow = ARROWS[colors[1]][directions[1]]

    first_char = chr(int(first_arrow[1:], 16))
    second_char = chr(int(second_arrow[1:], 16))

    arrow = f'{first_char}\n{second_char}'

    return arrow


def generate_a_game():
    choices = []
    for _ in range(6):
        combo = generate_arrows_combo()
        choices.append((get_text(combo), get_arrow(combo)))
    right_choice = random.randint(0, 5)
    return right_choice, choices


def create_button(parent, text, font, width, height, command, bg, fg, activebackground):
    """Create a button that works properly on macOS with colors."""
    if IS_MACOS:
        # On macOS, use highlightbackground for button color
        btn = tk.Button(
            parent,
            text=text,
            font=font,
            width=width,
            height=height,
            command=command,
            highlightbackground=bg,
            fg=fg,
            activeforeground=fg
        )
    else:
        btn = tk.Button(
            parent,
            text=text,
            font=font,
            width=width,
            height=height,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=activebackground
        )
    return btn


def set_button_color(btn, color):
    """Set button background color - works on both macOS and other platforms."""
    if IS_MACOS:
        btn.config(highlightbackground=color)
    else:
        btn.config(bg=color)


class GameGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Mind Games")
        self.root.configure(bg='#2b2b2b')
        
        self.score = 0
        self.wrong = 0
        self.right_choice = None
        self.choices = None
        self.arrows_revealed = False
        self.time_left = 0
        self.game_active = False
        self.timer_id = None
        self.sound_enabled = True
        
        # Setup frame (time input)
        self.setup_frame = tk.Frame(self.root, bg='#2b2b2b')
        self.setup_frame.pack(pady=50)
        
        tk.Label(
            self.setup_frame,
            text="Enter time (seconds):",
            font=("Arial", 18, "bold"),
            bg='#2b2b2b',
            fg='white'
        ).pack(pady=10)
        
        self.time_entry = tk.Entry(
            self.setup_frame,
            font=("Arial", 24),
            width=10,
            justify='center'
        )
        self.time_entry.pack(pady=10)
        self.time_entry.insert(0, "60")
        
        self.start_btn = create_button(
            self.setup_frame,
            text="Start Game",
            font=("Arial", 16, "bold"),
            width=15,
            height=2,
            command=self.start_game,
            bg='#00aa00',
            fg='white',
            activebackground='#00cc00'
        )
        self.start_btn.pack(pady=20)
        
        # Sound toggle button
        self.sound_btn = create_button(
            self.setup_frame,
            text="🔊 Sound: ON",
            font=("Arial", 12),
            width=15,
            height=1,
            command=self.toggle_sound,
            bg='#666666',
            fg='white',
            activebackground='#888888'
        )
        self.sound_btn.pack(pady=10)
        
        # History plot button
        self.history_btn = create_button(
            self.setup_frame,
            text="📊 View History",
            font=("Arial", 12),
            width=15,
            height=1,
            command=self.show_history_plot,
            bg='#666666',
            fg='white',
            activebackground='#888888'
        )
        self.history_btn.pack(pady=10)
        
        # Game frame (hidden initially)
        self.game_frame = tk.Frame(self.root, bg='#2b2b2b')
        
        # Timer label
        self.timer_label = tk.Label(
            self.game_frame,
            text="Time: 0",
            font=("Arial", 16, "bold"),
            bg='#2b2b2b',
            fg='#ffaa00'
        )
        self.timer_label.pack()
        
        # Question label (displays the text of the right choice)
        self.question_label = tk.Label(
            self.game_frame,
            text="",
            font=("Arial", 18, "bold"),
            bg='#2b2b2b',
            fg='white',
            pady=20
        )
        self.question_label.pack()
        
        # Score label
        self.score_label = tk.Label(
            self.game_frame,
            text="Score: 0",
            font=("Arial", 14),
            bg='#2b2b2b',
            fg='#00ff00'
        )
        self.score_label.pack()
        
        # Frame for arrow buttons
        self.buttons_frame = tk.Frame(self.game_frame, bg='#2b2b2b')
        self.buttons_frame.pack(pady=20)
        
        # Reveal button
        self.reveal_btn = create_button(
            self.buttons_frame,
            text="Show Arrows",
            font=("Arial", 16, "bold"),
            width=15,
            height=2,
            command=self.reveal_arrows,
            bg='#0066cc',
            fg='white',
            activebackground='#0088ff'
        )
        self.reveal_btn.grid(row=0, column=0, columnspan=3, pady=20)
        
        # Next button (shown after wrong answer)
        self.next_btn = create_button(
            self.buttons_frame,
            text="Next",
            font=("Arial", 16, "bold"),
            width=15,
            height=2,
            command=self.new_game,
            bg='#cc6600',
            fg='white',
            activebackground='#ff8800'
        )
        self.next_btn.grid(row=3, column=0, columnspan=3, pady=20)
        self.next_btn.grid_remove()
        
        self.buttons = []
        for i in range(6):
            row = (i // 3) + 1
            col = i % 3
            btn = create_button(
                self.buttons_frame,
                text="",
                font=("Arial Unicode MS", 32),
                width=4,
                height=2,
                command=lambda idx=i: self.check_answer(idx),
                bg='white',
                fg='black',
                activebackground='#eeeeee'
            )
            btn.grid(row=row, column=col, padx=10, pady=10)
            btn.grid_remove()  # Hide initially
            self.buttons.append(btn)
        
        # End game frame (hidden initially)
        self.end_frame = tk.Frame(self.root, bg='#2b2b2b')
        
        self.final_score_label = tk.Label(
            self.end_frame,
            text="",
            font=("Arial", 32, "bold"),
            bg='#2b2b2b',
            fg='#00ff00',
            pady=30
        )
        self.final_score_label.pack()
        
        self.restart_btn = create_button(
            self.end_frame,
            text="Play Again",
            font=("Arial", 16, "bold"),
            width=15,
            height=2,
            command=self.restart_game,
            bg='#0066cc',
            fg='white',
            activebackground='#0088ff'
        )
        self.restart_btn.pack(pady=20)
    
    def start_game(self):
        try:
            self.time_left = int(self.time_entry.get())
        except ValueError:
            self.time_left = 60
        
        self.initial_time = self.time_left
        self.score = 0
        self.wrong = 0
        self.game_active = True
        self.score_label.config(text="Score: 0")
        self.timer_label.config(text=f"Time: {self.time_left}")
        
        self.setup_frame.pack_forget()
        self.game_frame.pack(pady=20)
        
        self.new_game()
        self.update_timer()
    
    def update_timer(self):
        if not self.game_active:
            return
        
        self.timer_label.config(text=f"Time: {self.time_left}")
        
        if self.time_left <= 0:
            self.end_game()
            return
        
        self.time_left -= 1
        self.timer_id = self.root.after(1000, self.update_timer)
    
    def end_game(self):
        self.game_active = False
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
        
        self.game_frame.pack_forget()
        
        total = self.score + self.wrong
        if total > 0:
            percentage = (self.score / total) * 100
        else:
            percentage = 0
        
        stats = f"✓ Correct: {self.score}\n✗ Wrong: {self.wrong}\n\nScore: {percentage:.1f}%"
        self.final_score_label.config(text=stats)
        self.end_frame.pack(pady=50)
        
        # Play perfect sound if no mistakes and at least one answer
        if self.wrong == 0 and self.score > 0 and self.sound_enabled:
            try:
                pygame.mixer.music.load(PERFECT_SOUND)
                pygame.mixer.music.play()
            except:
                pass
        # Play fail sound if all answers are wrong
        elif self.score == 0 and self.wrong > 0 and self.sound_enabled:
            try:
                pygame.mixer.music.load(FAIL_SOUND)
                pygame.mixer.music.play()
            except:
                pass
        
        # Log the game to CSV
        self.log_game(percentage)
    
    def log_game(self, percentage):
        file_exists = os.path.exists(GAME_LOG_FILE)
        try:
            with open(GAME_LOG_FILE, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(['Date', 'Time', 'Timer (s)', 'Correct', 'Wrong', 'Score (%)'])
                now = datetime.now()
                writer.writerow([
                    now.strftime('%Y-%m-%d'),
                    now.strftime('%H:%M:%S'),
                    self.initial_time,
                    self.score,
                    self.wrong,
                    f'{percentage:.1f}'
                ])
        except:
            pass
    
    def restart_game(self):
        self.end_frame.pack_forget()
        self.setup_frame.pack(pady=50)
        
    def new_game(self):
        if not self.game_active:
            return
        self.right_choice, self.choices = generate_a_game()
        self.arrows_revealed = False
        
        # Display the text of the right choice
        right_text = self.choices[self.right_choice][0]
        self.question_label.config(text=right_text)
        
        # Hide arrows and show reveal button
        self.reveal_btn.grid()
        self.next_btn.grid_remove()
        for i, (text, arrow) in enumerate(self.choices):
            self.buttons[i].config(text=arrow)
            set_button_color(self.buttons[i], 'white')
            self.buttons[i].grid_remove()
    
    def reveal_arrows(self):
        self.arrows_revealed = True
        self.question_label.config(text="?")  # Hide the text
        self.reveal_btn.grid_remove()  # Hide the reveal button
        
        # Show all arrow buttons
        for btn in self.buttons:
            btn.grid()
    
    def check_answer(self, idx):
        if not self.arrows_revealed or not self.game_active:
            return
        
        # Disable further clicks by hiding arrows state
        self.arrows_revealed = False
        
        if idx == self.right_choice:
            self.score += 1
            self.score_label.config(text=f"Score: {self.score}")
            set_button_color(self.buttons[idx], '#00aa00')
            self.play_correct_sound()
            self.root.after(500, self.new_game)
        else:
            self.wrong += 1
            set_button_color(self.buttons[idx], '#aa0000')
            set_button_color(self.buttons[self.right_choice], '#00aa00')
            # Show the correct text again so user understands their error
            right_text = self.choices[self.right_choice][0]
            self.question_label.config(text=right_text)
            self.play_wrong_sound()
            # Show Next button
            self.next_btn.grid()
    
    def toggle_sound(self):
        self.sound_enabled = not self.sound_enabled
        if self.sound_enabled:
            self.sound_btn.config(text="🔊 Sound: ON")
        else:
            self.sound_btn.config(text="🔇 Sound: OFF")
    
    def play_correct_sound(self):
        if not self.sound_enabled:
            return
        try:
            pygame.mixer.music.load(CORRECT_SOUND)
            pygame.mixer.music.play()
        except:
            pass
    
    def play_wrong_sound(self):
        if not self.sound_enabled:
            return
        try:
            pygame.mixer.music.load(WRONG_SOUND)
            pygame.mixer.music.play()
        except:
            pass
    
    def show_history_plot(self):
        if not os.path.exists(GAME_LOG_FILE):
            messagebox.showinfo("No Data", "No game history found. Play some games first!")
            return
        
        dates = []
        scores = []
        
        try:
            with open(GAME_LOG_FILE, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                next(reader)  # Skip header
                for row in reader:
                    if len(row) >= 6:
                        date_str = f"{row[0]} {row[1]}"
                        dt = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
                        dates.append(dt)
                        scores.append(float(row[5]))
        except Exception as e:
            messagebox.showerror("Error", f"Could not read history: {e}")
            return
        
        if not dates:
            messagebox.showinfo("No Data", "No game history found. Play some games first!")
            return
        
        # Create the plot
        fig, ax = plt.subplots(figsize=(10, 6))
        fig.patch.set_facecolor('#2b2b2b')
        ax.set_facecolor('#2b2b2b')
        
        # Plot scores over time
        ax.plot(dates, scores, 'o-', color='#00ff00', linewidth=2, markersize=8, label='Score %')
        
        # Add a trend line (moving average)
        if len(scores) >= 3:
            window = min(5, len(scores))
            moving_avg = []
            for i in range(len(scores)):
                start = max(0, i - window + 1)
                moving_avg.append(sum(scores[start:i+1]) / (i - start + 1))
            ax.plot(dates, moving_avg, '--', color='#ffaa00', linewidth=2, label='Trend')
        
        # Styling
        ax.set_xlabel('Date', color='white', fontsize=12)
        ax.set_ylabel('Score (%)', color='white', fontsize=12)
        ax.set_title('Game History - Score Evolution', color='white', fontsize=14, fontweight='bold')
        ax.tick_params(colors='white')
        ax.spines['bottom'].set_color('white')
        ax.spines['top'].set_color('white')
        ax.spines['left'].set_color('white')
        ax.spines['right'].set_color('white')
        ax.set_ylim(0, 105)
        ax.axhline(y=100, color='#00aa00', linestyle=':', alpha=0.5, label='Perfect')
        ax.legend(facecolor='#404040', edgecolor='white', labelcolor='white')
        
        # Format x-axis dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d %H:%M'))
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        plt.show()
    
    def run(self):
        self.root.mainloop()


def main():
    game = GameGUI()
    game.run()


if __name__ == "__main__":
    main()
