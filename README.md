# Automations

Free-tool marketing automations for early-stage B2B SaaS teams, built by Tabitha Williams, marketing automation specialist.

Each automation lives in its own folder with its own README, so you can copy just the one you need.

**Portfolio page:** https://app.notion.com/p/Tabitha-Williams-Marketing-Operations-Portfolio-40afaeb86fd7810c9765f8b359ba3822?source=copy_link
**Contact:** t.automates@gmail.com

| Folder | What it is for | Tools |
| --- | --- | --- |
| [lead-capture-to-nurture](lead-capture-to-nurture/) | Capturing leads with a form, scoring them, setting Lead / MQL / SQL stages, alerting sales and sending a 3-email nurture sequence | HubSpot Free (form and CRM), Make, Google Sheets, Mailchimp |
| [funnel-leak-finder](funnel-leak-finder/) | Showing a founder how much revenue slow or missing lead follow-up costs, using their own funnel numbers, and which fix to start with | One HTML file, no dependencies |
| [weekly-lead-report](weekly-lead-report/) | Getting a lead summary by email every Monday without opening a dashboard | Google Sheets, Make |
| [competitor-ad-research](competitor-ad-research/) | Seeing what competitors advertise and which ads they keep running, using the free Meta, Google and LinkedIn ad libraries | Meta Ad Library, Google Ads Transparency Center, LinkedIn Ad Library |
| [ad-landing-page-match](ad-landing-page-match/) | Making landing pages match the ad that sent the click, and A/B testing the result | Free scorecard and test plan |
| [short-form-video-editor](short-form-video-editor/) | Turning raw talking-head clips into a captioned 9:16 short with one prompt: cut silences, add captions, export, with the crop following your face | ffmpeg, Whisper, OpenCV, yt-dlp, Claude Code |

More automations will be added here, one folder each.

> **Status:** tested end to end with dummy data on free plans. It has not been run for a live team yet, so there are no customer results in this repo.

## How this repo is organised

One folder per project, each with its own README. To add a project, copy `_project-template/`, rename it (lowercase, words joined by dashes, for example `lead-reporting-dashboard`), fill in the README and add a row to the table above.
