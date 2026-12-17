import pygame
from game import utils, constants

class MapDetails:
    def __init__(self):
        self.title = ""
        self.artist = ""
        self.creator = ""
        self.version = ""
        self.length = 0
        self.scroll_speed = 0.00
        self.BPM = 0

        self.image = pygame.image.load("assets/images/map_details_image.png").convert_alpha()
        self.image = pygame.transform.scale(self.image, (utils.scale_x(400), utils.scale_y(250)))

    def update(self, screen, recent_scores=None):
        screen.blit(self.image, (utils.scale_x(0), utils.scale_y(0)))

        font_tiny = utils.get_font(utils.scale_y(constants.SIZE_TINY))
        font_xtiny = utils.get_font(utils.scale_y(constants.SIZE_XTINY))
        details = [
            f"{self.title}",
            f"Artist: {self.artist}",
            f"Creator: {self.creator}",
            f"Version: {self.version}",
            f"Length: {utils.seconds_to_minutes_seconds(self.length)}",
            f"Scroll Speed: {self.scroll_speed}",
            f"BPM: {self.BPM}",
        ]

        title_text = font_tiny.render(details[0], True, "White")
        screen.blit(title_text, (utils.scale_x(3), utils.scale_y(10)))
        artist_text = font_xtiny.render(details[1], True, "White")
        screen.blit(artist_text, (utils.scale_x(5), utils.scale_y(50)))
        creator_text = font_xtiny.render(details[2], True, "White")
        screen.blit(creator_text, (utils.scale_x(5), utils.scale_y(90)))
        version_text = font_xtiny.render(details[3], True, "White")
        screen.blit(version_text, (utils.scale_x(5), utils.scale_y(130)))
        length_text = font_xtiny.render(details[4], True, "White")
        screen.blit(length_text, (utils.scale_x(5), utils.scale_y(170)))
        scroll_speed_text = font_xtiny.render(details[5], True, "White")
        screen.blit(scroll_speed_text, (utils.scale_x(150), utils.scale_y(170)))
        bpm_text = font_xtiny.render(details[6], True, "White")
        screen.blit(bpm_text, (utils.scale_x(5), utils.scale_y(210)))

        if recent_scores:
            panel = pygame.Surface(
                (utils.scale_x(400), utils.scale_y(470)),
                pygame.SRCALPHA
            )
            panel.fill((0, 0, 0, 190))
            screen.blit(panel, (utils.scale_x(0), utils.scale_y(250)))

            score_title = font_xtiny.render("Recent Scores (newest first)", True, "White")
            screen.blit(score_title, (utils.scale_x(5), utils.scale_y(258)))
            score_font = utils.get_font(utils.scale_y(11))

            for index, score in enumerate(recent_scores[:5]):
                card_rect = pygame.Rect(
                    utils.scale_x(5),
                    utils.scale_y(286 + index * 84),
                    utils.scale_x(390),
                    utils.scale_y(80)
                )
                pygame.draw.rect(screen, (45, 45, 45), card_rect)
                pygame.draw.rect(screen, (170, 170, 170), card_rect, utils.scale_x(1))

                score_lines = [
                    f"#{index + 1} Score: {score.get('Score', 'N/A')}",
                    f"Accuracy: {score.get('Accuracy', 'N/A')}",
                    f"Max Combo: {score.get('Max Combo', '0')}",
                    f"Perfect: {score.get('Perfect', '0')}   Good: {score.get('Good', '0')}",
                    f"Ok: {score.get('Ok', '0')}   Miss: {score.get('Miss', '0')}",
                ]
                for line_index, line in enumerate(score_lines):
                    screen.blit(
                        score_font.render(line, True, "White"),
                        (
                            card_rect.x + utils.scale_x(7),
                            card_rect.y + utils.scale_y(2 + line_index * 15)
                        )
                    )
