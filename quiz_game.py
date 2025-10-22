import pygame
import json
import random
import sys
import math
from typing import List, Dict, Tuple

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60

# Colors
DARK_BLUE = (44, 62, 80)
ORANGE = (230, 126, 34)
GREEN = (46, 125, 50)
WHITE = (255, 255, 255)
YELLOW = (255, 235, 59)
RED = (244, 67, 54)
LIGHT_GREEN = (76, 175, 80)
LIGHT_BLUE = (52, 152, 219)
PURPLE = (155, 89, 182)

class Particle:
    """Particle for animations"""
    def __init__(self, x, y, color, velocity):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.life = 60
        self.size = random.randint(5, 10)
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.3  # Gravity
        self.life -= 1
        self.size = max(1, self.size - 0.1)
    
    def draw(self, screen):
        if self.life > 0:
            alpha = int(255 * (self.life / 60))
            color = (*self.color, alpha)
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), int(self.size))

class CheckmarkAnimation:
    """Animated checkmark for correct answers"""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.progress = 0
        self.max_progress = 30
        self.particles = []
        
        # Create celebration particles
        for _ in range(20):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(3, 8)
            velocity = (math.cos(angle) * speed, math.sin(angle) * speed - 3)
            self.particles.append(Particle(x, y, LIGHT_GREEN, velocity))
    
    def update(self):
        self.progress = min(self.progress + 2, self.max_progress)
        for particle in self.particles:
            particle.update()
        self.particles = [p for p in self.particles if p.life > 0]
    
    def draw(self, screen):
        if self.progress < self.max_progress:
            # Draw checkmark with animation
            scale = self.progress / self.max_progress
            
            # Checkmark points
            start = (self.x - 30, self.y)
            middle = (self.x - 10, self.y + 30)
            end = (self.x + 40, self.y - 40)
            
            # Draw first part (to middle)
            if scale > 0:
                part1_end_x = start[0] + (middle[0] - start[0]) * min(scale * 2, 1)
                part1_end_y = start[1] + (middle[1] - start[1]) * min(scale * 2, 1)
                pygame.draw.line(screen, LIGHT_GREEN, start, (part1_end_x, part1_end_y), 12)
            
            # Draw second part (to end)
            if scale > 0.5:
                part2_scale = (scale - 0.5) * 2
                part2_end_x = middle[0] + (end[0] - middle[0]) * part2_scale
                part2_end_y = middle[1] + (end[1] - middle[1]) * part2_scale
                pygame.draw.line(screen, LIGHT_GREEN, middle, (part2_end_x, part2_end_y), 12)
        
        # Draw particles
        for particle in self.particles:
            particle.draw(screen)
    
    def is_finished(self):
        return self.progress >= self.max_progress and len(self.particles) == 0

class CrossAnimation:
    """Animated X mark for wrong answers"""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.progress = 0
        self.max_progress = 20
        self.shake_offset = 0
        self.shake_timer = 0
    
    def update(self):
        self.progress = min(self.progress + 2, self.max_progress)
        if self.progress >= self.max_progress and self.shake_timer < 10:
            self.shake_timer += 1
            self.shake_offset = math.sin(self.shake_timer * 2) * 5
    
    def draw(self, screen):
        scale = self.progress / self.max_progress
        offset = int(self.shake_offset)
        
        # Draw X with animation
        size = 35
        
        # First diagonal
        if scale > 0:
            line1_end_x = self.x - size + (2 * size * min(scale * 2, 1))
            line1_end_y = self.y - size + (2 * size * min(scale * 2, 1))
            pygame.draw.line(screen, RED, 
                           (self.x - size + offset, self.y - size), 
                           (line1_end_x + offset, line1_end_y), 10)
        
        # Second diagonal
        if scale > 0.5:
            line2_scale = (scale - 0.5) * 2
            line2_end_x = self.x + size - (2 * size * line2_scale)
            line2_end_y = self.y - size + (2 * size * line2_scale)
            pygame.draw.line(screen, RED,
                           (self.x + size + offset, self.y - size),
                           (line2_end_x + offset, line2_end_y), 10)
    
    def is_finished(self):
        return self.progress >= self.max_progress and self.shake_timer >= 10

class QuizQuestion:
    def __init__(self, question: str, options: List[str], correct_answer: int):
        self.question = question
        self.options = options
        self.correct_answer = correct_answer

class QuizGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("General Quiz Game - Multi-Level")
        self.clock = pygame.time.Clock()
        self.font_title = pygame.font.Font(None, 48)
        self.font_question = pygame.font.Font(None, 36)
        self.font_option = pygame.font.Font(None, 28)
        self.font_score = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 24)
        
        # Game state
        self.questions_db = self.load_questions()
        self.current_difficulty = None
        self.current_questions = []
        self.current_question_index = 0
        self.score = 0
        self.game_state = "menu"  # menu, level_select, playing, result
        self.selected_answer = None
        self.show_feedback = False
        self.feedback_timer = 0
        self.is_correct = False
        self.animation = None
        
        # UI elements
        self.option_buttons = []
        self.back_button = None
        self.setup_ui()
        
    def load_questions(self) -> Dict:
        """Load questions from JSON file"""
        try:
            with open('quiz_questions.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            # Fallback to embedded questions if file not found
            return self.get_default_questions()
    
    def get_default_questions(self) -> Dict:
        """Default questions if file not found"""
        return {
            "easy": [
                {"question": "What color is the sky?", "options": ["Green", "Blue", "Red", "Yellow"], "correct": 1},
                {"question": "How many legs does a dog have?", "options": ["2", "4", "6", "8"], "correct": 1},
                # Add more as needed
            ],
            "medium": [
                {"question": "What is the largest mammal?", "options": ["Elephant", "Blue Whale", "Hippo", "Giraffe"], "correct": 1},
                # Add more as needed
            ],
            "hard": [
                {"question": "What is the speed of light?", "options": ["299,792 km/s", "199,792 km/s", "399,792 km/s", "99,792 km/s"], "correct": 0},
                # Add more as needed
            ]
        }
    
    def setup_ui(self):
        """Setup UI button rectangles"""
        button_width = 450
        button_height = 80
        start_x = (SCREEN_WIDTH - button_width) // 2
        start_y = 350
        spacing = 100
        
        self.option_buttons = []
        for i in range(4):
            button_rect = pygame.Rect(start_x, start_y + i * spacing, button_width, button_height)
            self.option_buttons.append(button_rect)
    
    def draw_back_button(self):
        """Draw back button (only on non-menu screens)"""
        if self.game_state == "menu":
            return None
        
        back_button = pygame.Rect(20, 730, 150, 50)
        pygame.draw.rect(self.screen, LIGHT_BLUE, back_button, border_radius=10)
        back_text = self.font_option.render("<- HOME", True, WHITE)
        back_text_rect = back_text.get_rect(center=back_button.center)
        self.screen.blit(back_text, back_text_rect)
        
        return back_button
    
    def return_to_menu(self):
        """Return to main menu and reset game state"""
        self.game_state = "menu"
        self.current_difficulty = None
        self.current_questions = []
        self.current_question_index = 0
        self.score = 0
        self.selected_answer = None
        self.show_feedback = False
        self.animation = None
    
    def start_new_game(self, difficulty: str):
        """Start a new quiz game with selected difficulty"""
        self.current_difficulty = difficulty
        questions_data = self.questions_db.get(difficulty, [])
        
        # Convert to QuizQuestion objects and select 20 random questions
        all_questions = [
            QuizQuestion(q["question"], q["options"], q["correct"])
            for q in questions_data
        ]
        
        self.current_questions = random.sample(all_questions, min(20, len(all_questions)))
        self.current_question_index = 0
        self.score = 0
        self.game_state = "playing"
        self.selected_answer = None
        self.show_feedback = False
        self.animation = None
    
    def handle_answer(self, selected_option: int):
        """Handle player's answer selection"""
        if self.show_feedback:
            return
            
        current_q = self.current_questions[self.current_question_index]
        self.selected_answer = selected_option
        self.is_correct = selected_option == current_q.correct_answer
        
        if self.is_correct:
            self.score += 1
            # Create checkmark animation at center of screen
            self.animation = CheckmarkAnimation(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        else:
            # Create X animation at center of screen
            self.animation = CrossAnimation(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
            
        self.show_feedback = True
        self.feedback_timer = pygame.time.get_ticks()
    
    def next_question(self):
        """Move to next question or end game"""
        self.current_question_index += 1
        self.selected_answer = None
        self.show_feedback = False
        self.animation = None
        
        if self.current_question_index >= len(self.current_questions):
            self.game_state = "result"
    
    def draw_stars(self):
        """Draw decorative stars"""
        star_positions = [
            (150, 200), (1050, 200), (100, 400), (1100, 400),
            (80, 600), (1120, 600), (200, 700), (1000, 700)
        ]
        
        for pos in star_positions:
            points = []
            cx, cy = pos
            for i in range(10):
                angle = i * 36
                if i % 2 == 0:
                    radius = 20
                else:
                    radius = 8
                x = cx + radius * math.cos(math.radians(angle - 90))
                y = cy + radius * math.sin(math.radians(angle - 90))
                points.append((x, y))
            pygame.draw.polygon(self.screen, YELLOW, points)
    
    def draw_menu(self):
        """Draw the main menu"""
        self.screen.fill(DARK_BLUE)
        self.draw_stars()
        
        # Title
        title_text = self.font_title.render("General Quiz Game", True, WHITE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 150))
        title_bg = pygame.Rect(title_rect.left - 20, title_rect.top - 10, 
                              title_rect.width + 40, title_rect.height + 20)
        pygame.draw.rect(self.screen, ORANGE, title_bg, border_radius=10)
        self.screen.blit(title_text, title_rect)
        
        subtitle_text = self.font_question.render("Multi-Level Challenge!", True, WHITE)
        subtitle_rect = subtitle_text.get_rect(center=(SCREEN_WIDTH // 2, 210))
        self.screen.blit(subtitle_text, subtitle_rect)
        
        # Instructions
        instructions = [
            "Choose your difficulty level",
            "Answer 20 exciting questions",
            "Learn with fun animations",
            "",
            "Click START to begin!"
        ]
        
        for i, instruction in enumerate(instructions):
            if instruction:
                text = self.font_option.render(instruction, True, WHITE)
                text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, 280 + i * 35))
                self.screen.blit(text, text_rect)
        
        # Start button
        start_button = pygame.Rect(SCREEN_WIDTH // 2 - 100, 500, 200, 60)
        pygame.draw.rect(self.screen, GREEN, start_button, border_radius=10)
        start_text = self.font_score.render("START", True, WHITE)
        start_text_rect = start_text.get_rect(center=start_button.center)
        self.screen.blit(start_text, start_text_rect)
        
        return start_button
    
    def draw_level_select(self):
        """Draw level selection screen"""
        self.screen.fill(DARK_BLUE)
        self.draw_stars()
        
        # Title
        title_text = self.font_title.render("Select Difficulty", True, WHITE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 120))
        title_bg = pygame.Rect(title_rect.left - 20, title_rect.top - 10,
                              title_rect.width + 40, title_rect.height + 20)
        pygame.draw.rect(self.screen, ORANGE, title_bg, border_radius=10)
        self.screen.blit(title_text, title_rect)
        
        # Level buttons
        button_width = 300
        button_height = 120
        spacing = 50
        start_y = 250
        
        levels = [
            {"name": "EASY", "color": LIGHT_GREEN, "desc": "Simple questions for beginners"},
            {"name": "MEDIUM", "color": ORANGE, "desc": "Moderate challenge for learners"},
            {"name": "HARD", "color": RED, "desc": "Tough questions for experts"}
        ]
        
        buttons = []
        for i, level in enumerate(levels):
            button_x = 150 + i * (button_width + spacing)
            button = pygame.Rect(button_x, start_y, button_width, button_height)
            
            # Draw button
            pygame.draw.rect(self.screen, level["color"], button, border_radius=15)
            pygame.draw.rect(self.screen, WHITE, button, 4, border_radius=15)
            
            # Level name
            level_text = self.font_title.render(level["name"], True, WHITE)
            level_rect = level_text.get_rect(center=(button.centerx, button.centery - 15))
            self.screen.blit(level_text, level_rect)
            
            # Description
            desc_text = self.font_small.render(level["desc"], True, WHITE)
            desc_rect = desc_text.get_rect(center=(button.centerx, button.centery + 25))
            self.screen.blit(desc_text, desc_rect)
            
            buttons.append(button)
        
        return buttons
    
    def draw_game(self):
        """Draw the main game screen"""
        self.screen.fill(DARK_BLUE)
        self.draw_stars()
        
        if not self.current_questions:
            return
            
        current_q = self.current_questions[self.current_question_index]
        
        # Difficulty badge
        diff_colors = {"easy": LIGHT_GREEN, "medium": ORANGE, "hard": RED}
        diff_color = diff_colors.get(self.current_difficulty, WHITE)
        diff_badge = pygame.Rect(20, 20, 120, 40)
        pygame.draw.rect(self.screen, diff_color, diff_badge, border_radius=8)
        diff_text = self.font_option.render(self.current_difficulty.upper(), True, WHITE)
        diff_text_rect = diff_text.get_rect(center=diff_badge.center)
        self.screen.blit(diff_text, diff_text_rect)
        
        # Question number and score
        header_text = f"Q{self.current_question_index + 1}/20  •  Score: {self.score}"
        header_surface = self.font_score.render(header_text, True, WHITE)
        self.screen.blit(header_surface, (SCREEN_WIDTH - header_surface.get_width() - 20, 25))
        
        # Question background
        question_rect = pygame.Rect(150, 120, SCREEN_WIDTH - 300, 120)
        pygame.draw.rect(self.screen, ORANGE, question_rect, border_radius=10)
        
        # Question text (wrap if too long)
        question_words = current_q.question.split()
        lines = []
        current_line = ""
        for word in question_words:
            test_line = current_line + " " + word if current_line else word
            if self.font_question.size(test_line)[0] < question_rect.width - 40:
                current_line = test_line
            else:
                lines.append(current_line)
                current_line = word
        if current_line:
            lines.append(current_line)
        
        # Draw question lines
        line_height = 40
        total_height = len(lines) * line_height
        start_y = question_rect.centery - total_height // 2
        for i, line in enumerate(lines):
            question_text = self.font_question.render(line, True, WHITE)
            question_text_rect = question_text.get_rect(center=(question_rect.centerx, start_y + i * line_height))
            self.screen.blit(question_text, question_text_rect)
        
        # Answer options container
        option_rect = pygame.Rect(375, 280, 450, 340)
        pygame.draw.rect(self.screen, GREEN, option_rect, border_radius=10)
        
        for i, (option, button_rect) in enumerate(zip(current_q.options, self.option_buttons)):
            # Adjusted button positions
            adjusted_rect = pygame.Rect(395, 300 + i * 80, 410, 60)
            
            # Button color based on feedback
            button_color = WHITE
            text_color = DARK_BLUE
            
            if self.show_feedback and self.selected_answer is not None:
                if i == current_q.correct_answer:
                    button_color = LIGHT_GREEN
                    text_color = WHITE
                elif i == self.selected_answer and not self.is_correct:
                    button_color = RED
                    text_color = WHITE
            
            pygame.draw.rect(self.screen, button_color, adjusted_rect, border_radius=8)
            pygame.draw.rect(self.screen, DARK_BLUE, adjusted_rect, 3, border_radius=8)
            
            # Option circle
            circle_pos = (adjusted_rect.left + 20, adjusted_rect.centery)
            pygame.draw.circle(self.screen, text_color, circle_pos, 10)
            pygame.draw.circle(self.screen, button_color, circle_pos, 6)
            
            # Option text
            option_text = self.font_option.render(option, True, text_color)
            text_pos = (adjusted_rect.left + 45, adjusted_rect.centery - option_text.get_height() // 2)
            self.screen.blit(option_text, text_pos)
            
            # Update button rect for click detection
            self.option_buttons[i] = adjusted_rect
        
        # Draw animation
        if self.animation:
            self.animation.draw(self.screen)
        
        # Show feedback message
        if self.show_feedback and (not self.animation or self.animation.is_finished()):
            if self.is_correct:
                feedback_text = "Awesome! That's Correct! "
                feedback_color = LIGHT_GREEN
            else:
                correct_answer = current_q.options[current_q.correct_answer]
                feedback_text = f"Good try! Answer: {correct_answer}"
                feedback_color = ORANGE
                
            feedback_surface = self.font_option.render(feedback_text, True, WHITE)
            feedback_rect = pygame.Rect(200, 660, SCREEN_WIDTH - 400, 50)
            pygame.draw.rect(self.screen, feedback_color, feedback_rect, border_radius=10)
            feedback_text_rect = feedback_surface.get_rect(center=feedback_rect.center)
            self.screen.blit(feedback_surface, feedback_text_rect)
    
    def draw_result(self):
        """Draw the final result screen"""
        self.screen.fill(DARK_BLUE)
        self.draw_stars()
        
        # Title
        title_text = self.font_title.render("Quiz Complete!", True, WHITE)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 150))
        title_bg = pygame.Rect(title_rect.left - 20, title_rect.top - 10,
                              title_rect.width + 40, title_rect.height + 20)
        pygame.draw.rect(self.screen, ORANGE, title_bg, border_radius=10)
        self.screen.blit(title_text, title_rect)
        
        # Difficulty completed
        diff_text = f"Difficulty: {self.current_difficulty.upper()}"
        diff_surface = self.font_question.render(diff_text, True, WHITE)
        diff_rect = diff_surface.get_rect(center=(SCREEN_WIDTH // 2, 220))
        self.screen.blit(diff_surface, diff_rect)
        
        # Score
        score_text = f"Final Score: {self.score} / {len(self.current_questions)}"
        score_surface = self.font_title.render(score_text, True, WHITE)
        score_rect = score_surface.get_rect(center=(SCREEN_WIDTH // 2, 300))
        self.screen.blit(score_surface, score_rect)
        
        # Percentage
        percentage = (self.score / len(self.current_questions)) * 100
        percent_text = f"{percentage:.0f}% Correct"
        percent_surface = self.font_question.render(percent_text, True, YELLOW)
        percent_rect = percent_surface.get_rect(center=(SCREEN_WIDTH // 2, 360))
        self.screen.blit(percent_surface, percent_rect)
        
        # Encouragement message
        if percentage >= 90:
            message = "Outstanding! You're a genius! "
            message_color = LIGHT_GREEN
        elif percentage >= 75:
            message = "Excellent work! Keep it up! "
            message_color = LIGHT_GREEN
        elif percentage >= 60:
            message = "Great job! You did really well! "
            message_color = GREEN
        elif percentage >= 40:
            message = "Good effort! Keep learning! "
            message_color = ORANGE
        else:
            message = "Nice try! Practice makes perfect! "
            message_color = YELLOW
        
        message_surface = self.font_option.render(message, True, WHITE)
        message_rect = pygame.Rect(150, 430, SCREEN_WIDTH - 300, 70)
        pygame.draw.rect(self.screen, message_color, message_rect, border_radius=10)
        message_text_rect = message_surface.get_rect(center=message_rect.center)
        self.screen.blit(message_surface, message_text_rect)
        
        # Buttons
        play_again_button = pygame.Rect(SCREEN_WIDTH // 2 - 250, 550, 220, 60)
        menu_button = pygame.Rect(SCREEN_WIDTH // 2 + 30, 550, 220, 60)
        
        pygame.draw.rect(self.screen, GREEN, play_again_button, border_radius=10)
        pygame.draw.rect(self.screen, LIGHT_BLUE, menu_button, border_radius=10)
        
        play_text = self.font_score.render("PLAY AGAIN", True, WHITE)
        play_text_rect = play_text.get_rect(center=play_again_button.center)
        self.screen.blit(play_text, play_text_rect)
        
        menu_text = self.font_score.render("MAIN MENU", True, WHITE)
        menu_text_rect = menu_text.get_rect(center=menu_button.center)
        self.screen.blit(menu_text, menu_text_rect)
        
        return play_again_button, menu_button
    
    def handle_events(self):
        """Handle all game events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = event.pos
                
                # Check back button on all screens except menu
                if self.back_button and self.back_button.collidepoint(mouse_pos):
                    self.return_to_menu()
                    continue
                
                if self.game_state == "menu":
                    start_button = self.draw_menu()
                    if start_button.collidepoint(mouse_pos):
                        self.game_state = "level_select"
                
                elif self.game_state == "level_select":
                    buttons = self.draw_level_select()
                    if buttons[0].collidepoint(mouse_pos):  # Easy
                        self.start_new_game("easy")
                    elif buttons[1].collidepoint(mouse_pos):  # Medium
                        self.start_new_game("medium")
                    elif buttons[2].collidepoint(mouse_pos):  # Hard
                        self.start_new_game("hard")
                
                elif self.game_state == "playing":
                    if not self.show_feedback:
                        for i, button in enumerate(self.option_buttons):
                            if button.collidepoint(mouse_pos):
                                self.handle_answer(i)
                                break
                    else:
                        # Wait for animation and minimum time
                        if pygame.time.get_ticks() - self.feedback_timer > 2000:
                            if not self.animation or self.animation.is_finished():
                                self.next_question()
                
                elif self.game_state == "result":
                    play_again_button, menu_button = self.draw_result()
                    if play_again_button.collidepoint(mouse_pos):
                        self.start_new_game(self.current_difficulty)
                    elif menu_button.collidepoint(mouse_pos):
                        self.return_to_menu()
        
        return True
    
    def update(self):
        """Update game logic"""
        if self.animation:
            self.animation.update()
        
        if self.game_state == "playing" and self.show_feedback:
            # Auto-advance after animation completes
            if pygame.time.get_ticks() - self.feedback_timer > 3500:
                if not self.animation or self.animation.is_finished():
                    self.next_question()
    
    def draw(self):
        """Draw the current game state"""
        if self.game_state == "menu":
            self.draw_menu()
        elif self.game_state == "level_select":
            self.draw_level_select()
        elif self.game_state == "playing":
            self.draw_game()
        elif self.game_state == "result":
            self.draw_result()
        
        # Draw back button on all screens except menu
        self.back_button = self.draw_back_button()
        
        pygame.display.flip()
    
    def run(self):
        """Main game loop"""
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = QuizGame()
    game.run()