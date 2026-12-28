# Tutorial videos

Read `README.md` for the scripts and `publishing-guide.md` before writing titles, descriptions or posts. Add new findings to that guide.

## Rules

- Never change or delete anything in `recordings/`.
- Recordings are private: they can show browser tabs, bookmarks, folders and messages. Check every cut and image, and crop them out.
- Don't upload or publish anything, and don't add videos to git. Prepare the files in `upload/`.
- Don't retouch faces. Cropping is fine.
- Say what was checked and what wasn't. A transcript can't tell how something sounds: name the times to listen to.

## Style

- One video with chapters instead of several videos.
- Casual and genuine. Keep small jokes, cut stumbles and repetition.
- First and last words complete.
- Whatever is mentioned is on screen at that moment. If it's unclear what is meant, ask before animating it.
- Real screens rather than invented ones; simple animations where there is no footage.

## Workflow

1. `transcribe.py`, then list the usable takes with their times.
2. Suggest an order and what to record again, with the exact sentence to say.
3. Write the cuts in `video.toml` and run `cut.py`. Run `check.py` and look at the sheets of the whole video, not only at the changed parts.
4. Fix, then add extra pictures, labels and the end screen.
5. When the cut is final: subtitles, thumbnail (give options), texts, vertical clip. Run `check.py` again.

## Technical notes

- Word times can be 0.1-0.3 s off. `cut.py` moves each cut to the quietest moment within 0.08 s; for more, change the time. `exact = true` turns this off.
- Changing a cut moves everything after it: check the chapters, run `transcribe.py --final` again (it overwrites corrections in `english.srt`) and update the `[[short]]` times.
- In the vertical clip, keep the top 150 and the bottom 180 pixels free for the buttons of the apps.
- YouTube puts its end screen on the last 5-20 seconds. The end screen leaves the lower right free for a video.
- Change `video.toml` for a video, and the scripts only when all videos should change.
