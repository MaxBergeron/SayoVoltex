import pygame, sys, threading, time
from game import button, settings, states, constants, utils, music_player, get_game_objects, map_counters, game_objects, laser_cursor, song_tile, metronome, rhythm_stabalizer, score_records

active_popup = None
countdown_popup = None
in_editor = False
bpm_set = False


def map_loader(screen):
    global in_editor
    if constants.EDITOR_START_TIME != 0:
        in_editor = True
    else:
        in_editor = False

    if not in_editor:
        pygame.display.set_caption(constants.SELECTED_TILE.title)
    else:
        editor_metadata = song_tile.SongTile.parse_song_metadata(constants.EDITOR_MAP_PATH)
        pygame.display.set_caption("Testing")

    if not in_editor:
        map_background = pygame.image.load(constants.SELECTED_TILE.image_path)
    else:
        map_background = pygame.image.load("assets\\backgrounds\checkerboard_background.jpg")
    map_background = pygame.transform.scale(map_background, screen.get_size()).convert()

    dark_factor = constants.DARK_PERCENTAGE
    dark_map_background = map_background.copy()
    dark_map_background.fill((dark_factor * 255, dark_factor * 255, dark_factor * 255), special_flags=pygame.BLEND_MULT)

    map_lines_outline = pygame.image.load("assets/images/map_lines_outline.png")
    map_lines_outline = pygame.transform.scale(map_lines_outline, (utils.scale_x(400), utils.scale_y(720)))


    continue_button = button.Button(image=None, pos=(utils.scale_x(640), utils.scale_y(240)), 
                             text_input="Continue", font=utils.get_font(utils.scale_y(constants.SIZE_MEDIUM_SMALL)), 
                             base_color="#d7fcd4", hovering_color="White")
    retry_button = button.Button(image=None, pos=(utils.scale_x(640), utils.scale_y(360)), 
                             text_input="Retry", font=utils.get_font(utils.scale_y(constants.SIZE_MEDIUM_SMALL)), 
                             base_color="#d7fcd4", hovering_color="White")
    exit_button = button.Button(image=None, pos=(utils.scale_x(640), utils.scale_y(480)), 
                             text_input="Exit", font=utils.get_font(utils.scale_y(constants.SIZE_MEDIUM_SMALL)), 
                             base_color="#d7fcd4", hovering_color="White")
    
    game_settings = settings.load_settings()
    utils.set_keybindings(game_settings)
    
    counters = {
        "point_counter": map_counters.PointCounter(),
        "percentage_counter": map_counters.PercentageCounter(),
        "combo_counter": map_counters.ComboCounter()
        }
    
    cursor = laser_cursor.LaserCursor()

    paused = False
    wait_at_start = True
    playback_started = False
    global active_popup
    global countdown_popup
    
    elapsed_wait = 0
    countdown_displayed = [False, False, False]  
    WAIT_TIME = constants.INITIAL_WAIT_TIME_MS
    wait_time = WAIT_TIME

    x_center = constants.BASE_W // 2
    y_center = constants.BASE_H // 2

    current_time_ms = 0

    AUDIO_DELAY_MS = game_settings["audio_delay"]

    clock = pygame.time.Clock()

    hit_sound = pygame.mixer.Sound(constants.HIT_SOUND_PATH)
    hit_sound.set_volume(game_settings["sfx_volume"])
    tick_sound = pygame.mixer.Sound(constants.TICK_SOUND_PATH)
    tick_sound.set_volume(game_settings["sfx_volume"])
    whistle_sound = pygame.mixer.Sound(constants.WHISTLE_SOUND_PATH)
    whistle_sound.set_volume(game_settings["sfx_volume"])
    miss_sound = pygame.mixer.Sound(constants.MISS_SOUND_PATH)
    miss_sound.set_volume(game_settings["sfx_volume"])
    if not in_editor:
        hit_object_data = get_game_objects.parse_file(constants.SELECTED_TILE.song_data_path)
    else:
        hit_object_data = get_game_objects.parse_file(constants.EDITOR_MAP_PATH)

    laser_objects = hit_object_data["LaserObjects"]
    chain_lasers(laser_objects)

    pygame.mixer.music.stop()
    pygame.mixer.music.unload()

    player = None
    if not in_editor:
        audio_file_path = utils.convert_to_different_audio_type(constants.SELECTED_TILE.audio_path, "wav")
        player = music_player.MusicPlayer(audio_file_path)
        loaded, error = player.load()
        if not loaded:
            utils.show_error_modal(screen, str(error))
            return states.PLAY
    else:
        editor_audio_path = utils.convert_to_different_audio_type(editor_metadata.get("Audio Path", "NULL"), "ogg")
        player = music_player.MusicPlayer(editor_audio_path)
    player.set_volume(game_settings["music_volume"])

    while True:

        dt = clock.tick(240)
        knob_input = 0

        if wait_at_start and not in_editor:
            wait_time -= dt
            if not countdown_displayed[0]:
                spawn_countdown("3")
                countdown_displayed[0] = True
            if wait_time <= 0:
                wait_at_start = False
                if not playback_started:
                    player.play()
                    playback_started = True


            map_mouse_pos = pygame.mouse.get_pos()
            
            screen.blit(dark_map_background, (0, 0))
            
            for note in hit_object_data["HitObjects"]:
                note.draw(screen, 0)

            for laser in hit_object_data["LaserObjects"]:
                if laser.completed or not laser.is_on_screen(current_time_ms, screen.get_height(), margin=100):
                    continue
                laser.draw(screen, current_time_ms)

            screen.blit(map_lines_outline, (utils.scale_x(x_center - 200), 0))

            for counter in counters.values():
                counter.update(screen)    

            wait_time_thirds = [WAIT_TIME / 3, 2 * WAIT_TIME / 3]
            elapsed_wait += dt
            for i, t in enumerate(wait_time_thirds):
                if elapsed_wait > t and not countdown_displayed[i + 1]:
                    numToString = str(3 - (i + 1))
                    spawn_countdown(numToString)                    
                    countdown_displayed[i + 1] = True

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        paused = True
                        player.pause()
                        wait_at_start = False
                        continue
                    if event.key == utils.key_bindings["key_CW"]:
                        knob_input += 1
                    elif event.key == utils.key_bindings["key_CCW"]:
                        knob_input -= 1
            cursor.update_movement(knob_input, dt / 1000)
            cursor.draw(screen)

            if countdown_popup:
                screen.blit(countdown_popup["image"], countdown_popup["rect"])
                countdown_popup["timer"] -= dt
                if countdown_popup["timer"] <= 0:
                    countdown_popup = None

            pygame.display.flip()
            continue  # skip the rest of the loop while paused
        if not playback_started:
            player.play()  
            if in_editor:
                player.set_position_ms(constants.EDITOR_START_TIME)
            playback_started = True


        # Pause handling
        if paused:
            map_mouse_pos = pygame.mouse.get_pos()

            screen.blit(dark_map_background, (0, 0))
            
            for note in hit_object_data["HitObjects"]:
                note.draw(screen, current_time_ms)

            for laser in hit_object_data["LaserObjects"]:
                if laser.completed or not laser.is_on_screen(current_time_ms, screen.get_height(), margin=100):
                    continue
                laser.draw(screen, current_time_ms)

            screen.blit(map_lines_outline, (utils.scale_x(x_center - 200), 0))

            for counter in counters.values():
                counter.update(screen)    

            cursor.draw(screen)

            if active_popup:
                screen.blit(active_popup["image"], active_popup["rect"])

            pause_menu(screen, player)
            for b in [continue_button, retry_button, exit_button]:
                b.change_color(map_mouse_pos)
                b.update(screen)



            options_text = utils.get_font(utils.scale_y(constants.SIZE_XTINY)).render(
            f"{int(current_time_ms)} ms",
            True,
            (255,255,255))
            screen.blit(options_text, (10,300))
            fps = int(clock.get_fps())
            fps_text = utils.get_font(utils.scale_y(constants.SIZE_XTINY)).render(f"FPS: {fps}", True, (255,255,255))
            screen.blit(fps_text, (10, 250))

            
            pygame.display.flip()

            # Pause events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        player.unpause()
                        paused = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if continue_button.check_for_input(map_mouse_pos):
                        player.unpause()
                        paused = False
                    elif retry_button.check_for_input(map_mouse_pos):
                        active_popup = None
                        return states.MAP
                    elif exit_button.check_for_input(map_mouse_pos):
                        active_popup = None
                        player.stop()
                        return states.PLAY
            continue  # skip the rest of the loop while paused

        # Update time 
        current_time_ms = player.get_position_ms()

        # Draw background
        screen.blit(dark_map_background, (0, 0))

        # Event handling
        event_list = pygame.event.get()
        lane_actions = {"key_1", "key_2", "key_3"}
        note_input_window_ms = constants.HIT_WINDOW * constants.MISS_WINDOW_RATIO
        expected_lane_actions = {
            utils.convert_int_to_key(note.key)
            for note in hit_object_data["HitObjects"]
            if abs(current_time_ms - note.time) <= note_input_window_ms
            or (
                note.duration > 0
                and note.hold_started
                and note.time <= current_time_ms <= note.time + note.duration
            )
        }

        for event in event_list:
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if in_editor:
                        metadata, objectdata, bpdata = utils.parse_song_file(constants.EDITOR_MAP_PATH)
                        return states.EDITOR, metadata, objectdata, bpdata, constants.EDITOR_MAP_PATH
                    paused = True
                    continue

                key_str = utils.get_action_from_key(event.key)
                # Handle Ghost Taps
                if (
                    key_str in lane_actions
                    and expected_lane_actions
                    and key_str not in expected_lane_actions
                ):
                    counters["combo_counter"].value = 0
                    counters["combo_counter"].update_text_surface()
                    counters["percentage_counter"].add_hit(0)
                for note in hit_object_data["HitObjects"]:
                    if note.hit or note.miss or note.hold_complete or not note.is_on_screen(current_time_ms, screen.get_height()):
                        continue

                    # TAP note
                    if note.duration == 0 and utils.convert_int_to_key(note.key) == key_str:
                        # Hit within window
                        if abs(current_time_ms - note.time) <= constants.HIT_WINDOW * constants.MISS_WINDOW_RATIO:
                            if abs(current_time_ms - note.time) <= constants.HIT_WINDOW:
                                note.hit = True
                                hit_sound.play()
                                evaluate_note(screen, note, current_time_ms, counters["point_counter"], counters["percentage_counter"], counters["combo_counter"])
                            else:
                                note.miss = True
                                play_miss_sound_smart(counters["combo_counter"], miss_sound)
                                evaluate_note(screen, note, current_time_ms, counters["point_counter"], counters["percentage_counter"], counters["combo_counter"])

                    # HOLD note
                    elif utils.convert_int_to_key(note.key) == key_str:
                        if abs(current_time_ms - note.time) <= constants.HIT_WINDOW and not note.hold_started:
                            note.hold_started = True
                            note.holding = True
                            hit_sound.play()

                        elif note.time < current_time_ms < note.time + note.duration and not note.hold_started:
                            note.holding = True
                            hit_sound.play()
                
                # Handle cursor movement
                knob_input = 0
                if event.key == utils.key_bindings["key_CW"]:
                    knob_input += 1
                elif event.key == utils.key_bindings["key_CCW"]:
                    knob_input -= 1

            elif event.type == pygame.KEYUP:
                key_str = utils.get_action_from_key(event.key)
                for note in hit_object_data["HitObjects"]:
                    if note.hit or note.miss or note.hold_complete or not note.is_on_screen(current_time_ms, screen.get_height()):
                        continue

                    # HOLD release
                    if note.duration > 0 and (note.hold_started or note.holding) and utils.convert_int_to_key(note.key) == key_str:
                        if abs(current_time_ms - (note.time + note.duration)) <= constants.HIT_WINDOW:
                            note.hold_complete = True
                            hit_sound.play()
                            evaluate_note(screen, note, current_time_ms, counters["point_counter"], counters["percentage_counter"], counters["combo_counter"])
                        note.holding = False

        

        # Update cursor position
        cursor.update_movement(knob_input, dt / 1000)

        for note in hit_object_data["HitObjects"]:
            if note.hit or note.miss or not note.is_on_screen(current_time_ms, screen.get_height()):
                continue
            # TAP note auto-miss
            if note.duration == 0 and current_time_ms - note.time > constants.HIT_WINDOW:
                note.miss = True
                play_miss_sound_smart(counters["combo_counter"], miss_sound)
                evaluate_note(screen, note, current_time_ms, counters["point_counter"], counters["percentage_counter"], counters["combo_counter"])


            # HOLD note auto-miss if never started
            elif note.duration > 0 and not note.hold_started and current_time_ms > note.time + note.duration + constants.HIT_WINDOW:
                note.miss = True
                play_miss_sound_smart(counters["combo_counter"], miss_sound)
                evaluate_note(screen, note, current_time_ms, counters["point_counter"], counters["percentage_counter"], counters["combo_counter"])

        # Draw notes
        for note in hit_object_data["HitObjects"]:
            note.draw(screen, current_time_ms)
        
        lasers = hit_object_data["LaserObjects"]
        for laser_index, laser in enumerate(lasers):
            wait_time = constants.CURSOR_SNAP_WAIT_MS
            prev = lasers[laser_index - 1] if laser_index > 0 else None

            if (
                prev
                and prev.end_time < laser.start_time
                and prev.artificial_end_time + wait_time < current_time_ms < laser.start_time
                and not laser.cursor_positioned
            ):
                laser.cursor_positioned = True
                cursor.set_position(laser.start_pos)
                cursor.left_edge = cursor.position_x
                cursor.right_edge = cursor.position_x + cursor.length

            if laser.completed or not laser.is_on_screen(current_time_ms, screen.get_height(), margin=100):
                continue

            laser.draw(screen, current_time_ms)
            evaluate_laser(screen, laser, cursor, current_time_ms, tick_sound, whistle_sound, counters["point_counter"], counters["percentage_counter"], counters["combo_counter"])
        
        # Draw lanes and counters
        screen.blit(map_lines_outline, (utils.scale_x(x_center - 200), 0))
        for counter in counters.values():
            counter.update(screen)
            
        cursor.draw(screen)

        # Draw accuracy popups
        if active_popup:
            screen.blit(active_popup["image"], active_popup["rect"])
            active_popup["timer"] -= dt
            if active_popup["timer"] <= 0:
                active_popup = None

        if not in_editor:
            if current_time_ms >= constants.SELECTED_TILE.length * 1000:
                active_popup = None 
                player.stop()
                try:
                    score_records.save_score(constants.SELECTED_TILE.song_folder_path, counters)
                except OSError as error:
                    utils.show_error_modal(screen, "Could not save score: " + str(error))
                return (states.MAP_COMPLETE, counters)
        else:
            editor_song_length = int(editor_metadata.get("Length") or 0)
            if current_time_ms >= editor_song_length * 1000:
                active_popup = None 
                player.stop()
                metadata, objectdata, bpdata = utils.parse_song_file(constants.EDITOR_MAP_PATH)
                return states.EDITOR, metadata, objectdata, bpdata, constants.EDITOR_MAP_PATH



        # Update time 
        options_text = utils.get_font(utils.scale_y(constants.SIZE_XTINY)).render(
            f"{int(current_time_ms)} ms",
            True,
            (255,255,255))
        screen.blit(options_text, (10,300))
        fps = int(clock.get_fps())
        fps_text = utils.get_font(utils.scale_y(constants.SIZE_XTINY)).render(f"FPS: {fps}", True, (255,255,255))
        screen.blit(fps_text, (10, 250))



        pygame.display.flip()



def draw_lanes(screen, x_center):
    lane_offsets = [-150, -50, 50, 150]
    lane_positions = [x_center + offset for offset in lane_offsets]

    # Vertical lanes
    for x in lane_positions:
        pygame.draw.line(
            screen,
            (255, 255, 255),
            (utils.scale_x(x), 0),
            (utils.scale_x(x), utils.scale_y(1080)),
            max(1, utils.scale_x(3)),
        )

    # Side boundaries
    pygame.draw.line(
        screen, (255, 255, 255),
        (utils.scale_x(x_center + 200), 0),
        (utils.scale_x(x_center + 200), utils.scale_y(1080)),
        max(1, utils.scale_x(3)),
    )
    pygame.draw.line(
        screen, (255, 255, 255),
        (utils.scale_x(x_center - 200), 0),
        (utils.scale_x(x_center - 200), utils.scale_y(1080)),
        max(1, utils.scale_x(3)),
    ) 
    # Horizontal hit line
    pygame.draw.line(
        screen, (255, 0, 0),
        (utils.scale_x(x_center - 202), utils.scale_x(constants.HIT_LINE_Y)),
        (utils.scale_x(x_center + 202), utils.scale_x(constants.HIT_LINE_Y)),
        max(1, utils.scale_y(10)),
    )

def pause_menu(screen, player):
    if player is not None and player.is_playing:
        player.pause()

    popup_width, popup_height = utils.scale_x(500), utils.scale_y(350)
    popup_x = (screen.get_width() - popup_width) // 2
    popup_y = (screen.get_height() - popup_height) // 2
    popup = pygame.Surface((popup_width, popup_height), pygame.SRCALPHA)
    popup.fill((50, 50, 50, 180))

    screen.blit(popup, (popup_x, popup_y))
    
def evaluate_note(screen, note, current_time_ms, point_counter, percentage_counter, combo_counter):

    if note.duration == 0 and note.hit:
        if abs(current_time_ms - note.time) <= (constants.HIT_WINDOW/2):
            hit_percent = 100
            combo_counter.value += 1
            point_counter.value += 300
            spawn_popup("perfect")

        elif abs(current_time_ms - note.time) <= (constants.HIT_WINDOW/1.5):
            hit_percent = 50
            combo_counter.value += 1
            point_counter.value += 150
            spawn_popup("good")

        elif abs(current_time_ms - note.time) <= (constants.HIT_WINDOW):
            hit_percent = 25
            combo_counter.value += 1
            point_counter.value += 50
            spawn_popup("ok")
    elif note.hold_started or note.hold_complete:
        if note.hold_started and note.holding and note.hold_complete:
            hit_percent = 100
            combo_counter.value += (2 + int(note.duration * 0.5 / 300))
            point_counter.value += 300 + note.duration * 0.5
            spawn_popup("perfect")
        else:
            hit_percent = 50
            combo_counter.value += 1
            point_counter.value +=150
            spawn_popup("good")
    else:
        hit_percent = 0
        combo_counter.value = 0
        spawn_popup("miss")


    point_counter.update_text_surface()
    combo_counter.update_text_surface()
    percentage_counter.add_hit(hit_percent)

def evaluate_laser(screen, laser, cursor, current_time_ms, tick_sound, whistle_sound, point_counter, percentage_counter, combo_counter):
    if laser.miss or laser.completed or current_time_ms < laser.start_time:
        return
    
    percent = 0

    min_x, max_x = laser.get_x_at_y(current_time_ms, utils.scale_y(constants.HIT_LINE_Y))
    if min_x is None or max_x is None:
        return
    
    # Instant laser logic
    if laser.start_time == laser.end_time:
        quarter_lane_width = utils.scale_x(constants.LANE_WIDTH) / 4
        offset = utils.scale_x(constants.INSTANT_LASER_OFFSET)

        if laser.direction == "right":
            start_x = game_objects.LaserObject.laser_x_from_norm(laser.start_pos) - quarter_lane_width
            end_x = game_objects.LaserObject.laser_x_from_norm(laser.end_pos) + quarter_lane_width
        else: 
            start_x = game_objects.LaserObject.laser_x_from_norm(laser.start_pos) + quarter_lane_width
            end_x = game_objects.LaserObject.laser_x_from_norm(laser.end_pos) - quarter_lane_width

        if laser.direction == "right":
            # Start touched
            if cursor.position_x < start_x + offset or laser.start_touched:
                laser.start_touched = True
                # End touched
                if cursor.position_x + cursor.length > end_x - offset:
                    laser.completed = True
                    whistle_sound.play()
                    point_counter.value += 300
                    percentage_counter.add_hit(100)
                    spawn_popup("perfect")
                
                elif current_time_ms > laser.artificial_end_time - constants.MARGIN_MS:
                    laser.miss = True
                    combo_counter.value = 0
                    percentage_counter.add_hit(0)
                    spawn_popup("miss")
            else:
                laser.miss = True
                combo_counter.value = 0
                percentage_counter.add_hit(0)
                spawn_popup("miss")
            if not laser.next_laser:
                temp_laser = laser.prev_laser
                while temp_laser is not None:
                    temp_laser.completed = True
                    temp_laser = temp_laser.prev_laser
        else:
            # Start touched
            if cursor.position_x + cursor.length > start_x - offset or laser.start_touched:
                laser.start_touched = True
                # End touched
                if cursor.position_x < end_x + offset:
                    laser.completed = True
                    whistle_sound.play()
                    point_counter.value += 300
                    percentage_counter.add_hit(100)
                    spawn_popup("perfect")
                elif current_time_ms > laser.artificial_end_time - constants.MARGIN_MS:
                    laser.miss = True
                    combo_counter.value = 0
                    percentage_counter.add_hit(0)
                    spawn_popup("miss")
            else:
                laser.miss = True
                combo_counter.value = 0
                percentage_counter.add_hit(0)
                spawn_popup("miss")
            if not laser.next_laser:
                temp_laser = laser.prev_laser
                while temp_laser is not None:
                    temp_laser.completed = True
                    temp_laser = temp_laser.prev_laser




    overlap = not (cursor.right_edge < min_x or cursor.left_edge > max_x)
    # Check for late start
    if (overlap and current_time_ms > laser.start_time + constants.MARGIN_MS and not laser.lateness_checked) or laser.late_start:

        if not laser.late_start:
            combo_counter.value = 0

        laser.late_start = True
        # Set conncted lasers to late start as well
        if laser.is_chained_to_next and laser.next_laser:
            laser.next_laser.late_start = True
    elif overlap and current_time_ms <= laser.start_time + constants.MARGIN_MS and not laser.lateness_checked:
        laser.lateness_checked = True

    # Hold started
    if overlap and not laser.holding:
        laser.holding = True
        laser.started = True
        if laser.is_chained_from_prev and laser.prev_laser:
            laser.last_tick_time = laser.prev_laser.last_tick_time
            laser.total_hold_time = laser.prev_laser.total_hold_time
        else:
            laser.last_tick_time = current_time_ms
            laser.total_hold_time = 0        
            tick_sound.play()
            combo_counter.value += 1

    # Hold continues
    elif overlap and laser.holding:
        if laser.last_tick_time is None:
            laser.last_tick_time = current_time_ms
        if not in_editor and not bpm_set:
            bpm = constants.SELECTED_TILE.BPM
        elif not bpm_set:
            editor_metadata = song_tile.SongTile.parse_song_metadata(constants.EDITOR_MAP_PATH)
            bpm = int(editor_metadata.get("BPM") or 0)
        ms_per_16th = 60000 / (bpm * 4)

        # total ticks since chain started
        total_ticks = (current_time_ms - int(laser.chain_start_time)) // ms_per_16th

        if not hasattr(laser, "last_tick_index"):
            laser.last_tick_index = -1

        new_ticks = total_ticks - laser.last_tick_index

        if new_ticks > 0:
            laser.last_tick_index = total_ticks
            tick_sound.play()
            point_counter.value += 50 * int(new_ticks)
            combo_counter.value += 1
            gave_percentage = False
            if not gave_percentage and laser.total_hold_time >= laser.end_time - laser.start_time and not laser.start_time == laser.end_time:
                combo_counter.value += 1
                percent = 100
                percentage_counter.add_hit(percent)
                gave_percentage = True
            
        # Continue if laser would reach end
        if (current_time_ms >= laser.artificial_end_time - constants.MARGIN_MS and not laser.is_chained_to_next):
            laser.completed = True
            laser.holding = False

            if overlap and not laser.late_start:
                if not laser.miss:
                    whistle_sound.play()
                    point_counter.value += 300
                    percentage_counter.add_hit(100)
                    spawn_popup("perfect")

            elif laser.late_start:
                whistle_sound.play()
                point_counter.value += 100
                percentage_counter.add_hit(25)
                spawn_popup("ok")

            else:
                laser.miss = True
                combo_counter.value = 0
                spawn_popup("miss")
            if not laser.next_laser:
                temp_laser = laser.prev_laser
                while temp_laser is not None:
                    temp_laser.completed = True
                    temp_laser = temp_laser.prev_laser

    # Hold breaks
    elif laser.holding and not overlap:
        # Hold break after starting
        if not laser.miss and laser.started:
            combo_counter.value = 0
            spawn_popup("miss")
            percent = 25
            percentage_counter.add_hit(percent)
        elif not laser.miss and not laser.started:
            percent = 0
            percentage_counter.add_hit(percent)
        laser.miss = True
        laser.holding = False
        combo_counter.value = 0
        spawn_popup("miss")
    
    point_counter.update_text_surface()
    combo_counter.update_text_surface()
    
def spawn_popup(type):
    global active_popup
    popup_image = constants.ACCURACY_POPUPS[type]
    popup_rect = popup_image.get_rect(center=utils.scale_pos(constants.BASE_W // 2, constants.BASE_H // 2))
    active_popup = {
        "image": popup_image,
        "rect": popup_rect,
        "timer": 300  
    }

def spawn_countdown(type):
    global countdown_popup
    popup_image = constants.COUNTDOWN_POPUPS[type]
    popup_rect = popup_image.get_rect(center=utils.scale_pos(constants.BASE_W // 2, constants.BASE_H // 2))
    countdown_popup = {
        "image": popup_image,
        "rect": popup_rect,
        "timer": 300  
    }

def chain_lasers(lasers):
    if not lasers:
        return

    # Sort by time
    lasers.sort(key=lambda l: l.start_time)

    # Reset defaults first
    for laser in lasers:
        laser.prev_laser = None
        laser.next_laser = None
        laser.is_chained_from_prev = False
        laser.is_chained_to_next = False
        laser.chain_start_time = laser.start_time
        laser.chain_first = laser
        laser.chain_last = laser

    current_chain = [lasers[0]]

    for i in range(1, len(lasers)):
        prev = lasers[i - 1]
        curr = lasers[i]

        if prev.end_time == curr.start_time:
            curr.prev_laser = prev
            prev.next_laser = curr

            curr.is_chained_from_prev = True
            prev.is_chained_to_next = True
            curr.chain_start_time = prev.chain_start_time
            current_chain.append(curr)
        else:
            finalize_chain(current_chain)
            current_chain = [curr]

    finalize_chain(current_chain)

def finalize_chain(chain):
    if not chain:
        return

    first = chain[0]
    last = chain[-1]

    for laser in chain:
        laser.chain_first = first
        laser.chain_last = last


def play_miss_sound_smart(combo_counter, miss_sound):
    if combo_counter.value > 10:
        miss_sound.play()