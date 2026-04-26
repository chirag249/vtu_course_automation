# VTU Course Automation

A Python Playwright script to automate viewing and progressing through lecture videos on the VTU online platform.

> [!WARNING]
> The VTU site is often very buggy, slow, and throws random 500 server errors. The script is designed to catch these and retry, but it may still skip ahead or fail on occasion. **Always re-run the script 3-4 times** to ensure everything is fully completed. Do not just assume it finished flawlessly on the first try! And it is also designed to skip the already completed ones so no issues with rewatching shit again when re-running

## Setup

1. Clone the repository.
2. Install Python dependencies:
   ```bash
   pip install playwright
   playwright install chromium
   ```
3. Open `auto_player.py` and update the config variables at the top of the file:
   - `USERNAME`: Your VTU login email.
   - `PASSWORD`: Your VTU password.
   - `COURSE_URL`: The URL to your specific course's learning dashboard.

## Specifying Video Titles (Lectures)

The script relies on a predefined list of lectures grouped by their week. Because the VTU platform doesn't use a uniform naming scheme, you must specify the exact week number and the exact lecture string as it appears on the page.

In `auto_player.py`, update the `LECTURES` array with tuples containing `("WEEK_NUMBER", "LECTURE_NAME")`. 

For example, if Week 03 contains "Lecture 2 Experimental Methodology", you add:
```python
LECTURES = [
    ("03", "Lecture 2 Experimental Methodology"),
    # Add more lectures here...
]
```
Ensure the string matches the site's text exactly (though capitalization and extra spaces are handled automatically).

## Running the Automation

Once your configuration and lecture lists are set, run the script:

```bash
python auto_player.py
```

The script will automatically log in, navigate to your course, detect which lectures have already been completed, and stream the remaining lectures at 2x speed (with audio muted and resolution lowered to save bandwidth).

Also you can many scripts with 3 weeks worth of content to cover in each file and run them simultanously to get the shit done faster.
