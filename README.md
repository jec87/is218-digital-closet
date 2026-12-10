
# My Digital Closet

## Project Overview

My Digital Closet is a web application that helps college students and young adults organize their clothing, plan outfits, and save their favorite combinations.

## Target Audience

College students and young adults who want a simple way to manage their wardrobe and plan outfits without feeling overwhelmed.

## Two Project Ideas

### Option 1: Digital Closet & Outfit Planner

Users can create accounts, add clothing items, create outfits, and save their favorite outfit combinations.

### Option 2: Habit Tracker

Users can create accounts, record daily habits, track their progress, and view their completed activities.

## Final Choice

I chose Digital Closet because it allows me to combine creative design with programming. I also think it would be useful for students who want to organize their clothes and save time choosing outfits.

This project will help me practice authentication, databases, testing, and user interface design.

## Technology Stack

- Python and Flask: Backend
- SQLite: Database
- HTML and CSS: Frontend
- pytest: Automated testing
- GitHub: Version control and documentation

## Planned Features

1. User registration and secure login
2. Add and organize clothing items
3. Create outfits using saved clothing
4. Save outfits and view private outfit history
5. Update account information

## Five User Stories

1. As a user, I want to create an account so my wardrobe stays private.
2. As a user, I want to add clothing items so I can organize what I own.
3. As a user, I want to combine clothing items so I can create outfits.
4. As a user, I want to save outfits so I can view them again later.
5. As a user, I want to update my account information so I can manage my profile.

## Architecture

Browser (HTML/CSS)
        |
        v
Flask Application (Python)
        |
        v
SQLite Database
        |
        v
Users, Clothing Items, Saved Outfits

The browser will display the website. Flask will handle user requests, authentication, and outfit creation. SQLite will store user accounts, clothing items, and saved outfits.

## Security and Privacy

- Passwords will be securely hashed.
- Users will need to log in to access their wardrobe.
- Users will only be able to view and edit their own clothing and outfits.
- Account information will be validated before updates.

## Creative Experiment

I want to test whether organizing clothing by categories or showing everything in a visual grid makes outfit planning easier.

I plan to compare both layouts and ask a classmate which one is easier to understand and use.

Status: Planned, not yet tested.

## Testing Plan

I plan to use pytest to test:

- User registration and login
- Invalid login attempts
- Adding clothing items
- Saving and retrieving outfits
- Preventing access to another user's records
- Updating account information

Status: Tests have not been run yet.

## AI Assistance

I used ChatGPT to help compare possible features.

I will verify technical recommendations using official documentation and test the implementation myself.

## Current Status

IS218-003 Review 1: Planning stage.

The project concept, target audience, planned features, technology stack, and initial architecture have been identified.

The application has not been implemented yet.

## Research Site


## Research Site

My Digital Closet Development Research Website:

https://jec87.github.io/is218-digital-closet/

This website documents my programming research,
technology choices, project comparison,
architecture, and planned creative experiment.

## Peer Review

GitHub Issue #1:
https://github.com/jec87/is218-digital-closet/issues/1

My reviewer said the website was organized
and thorough. They also agreed that a visual
clothing grid would be useful.

I plan to test the visual grid against a
category-based layout during development.

## Career Research Site

Link to be added when available.

## Next Steps

1. Create and publish my AI/programming research website.
2. Research Flask authentication and SQLite.
3. Collect feedback from a classmate.
4. Record feedback and decisions in GitHub issues.
5. Begin implementing the application in a later stage.

## Improve and Hand Off

### Project Links

- Repository: https://github.com/jec87/is218-digital-closet
- Creative Research: https://jec87.github.io/is218-digital-closet/
- Automated Checks: https://github.com/jec87/is218-digital-closet/actions
- Peer Feedback: https://github.com/jec87/is218-digital-closet/issues/2
- Automated Tests: https://github.com/jec87/is218-digital-closet/blob/main/tests/test_app.py

### Project Overview

Digital Closet is a personal wardrobe application that allows users to organize clothing, create outfits, discover inspiration, and save their favorite looks privately.

### Peer Feedback and Improvements

My classmate liked the original application but suggested several improvements:

- Upload pictures of actual clothing.
- Organize uploaded clothing into categories.
- Allow users to delete uploaded clothing.
- Add a Pinterest-inspired outfit inspiration page.
- Explore virtual try-on using a model.

Based on this feedback, I implemented personal clothing uploads, expandable category folders, clothing deletion, and a Discover page.

The Discover page provides curated outfit combinations that users can save to their personal collection.

### Problems and Solutions

During testing, the application encountered a local server access issue. I switched to port 5001 and confirmed that the application was accessible again.

The Discover page also returned an internal server error because the template interpreted a dictionary key as a Python method. I corrected the template and added an automated regression test.

### Setup Instructions

1. Clone the repository:

       git clone https://github.com/jec87/is218-digital-closet.git

2. Enter the project folder:

       cd is218-digital-closet

3. Create and activate a virtual environment:

       python3 -m venv .venv
       source .venv/bin/activate

4. Install dependencies:

       pip install -r requirements.txt

5. Start the application:

       python -m flask --app app:create_app run --port 5001

6. Open http://127.0.0.1:5001 in a browser.

### Reviewer Task

Create an account, sign in, upload a clothing photo, select a category, create an outfit, and save it.

Sign out and sign back in to find the saved outfit.

Explore the Discover page, save an inspiration outfit, delete an uploaded clothing item, and update the account username.

### Testing and Verification

I ran the following command:

    python -m pytest -v --cov=app --cov-report=term-missing

Results:

- 28 automated tests passed.
- 93% code coverage.
- Testing completed in 7.74 seconds.
- GitHub Actions CI passed.
- GitHub Pages deployment passed.

The automated tests verify authentication, private history, account updates, clothing uploads, category organization, deletion permissions, outfit persistence, and the Discover page.

I also manually checked the updated application.

### Design Pattern

I used the Factory design pattern through the create_app() function.

This allows the application to be created with different configurations. Automated tests can use temporary databases without affecting actual user data.

I chose Flask and SQLite because they are lightweight and suitable for a small personal wardrobe application.

### AI Assistance

I used ChatGPT to assist with programming, interface design, debugging, and automated test development.

I verified the generated code by running the application locally, reviewing terminal errors, executing automated tests, and checking GitHub Actions.

Classmate feedback helped guide the application's improvements.

### Current Limitations and Future Development

- AI-powered virtual try-on is planned but not implemented.
- The Discover page uses curated inspiration rather than a live Pinterest integration.
- The Flask application currently runs locally.
- Further usability testing with additional users is planned.
- Additional clothing categories and personalized outfit recommendations could be added.


### Final Peer Review

After implementing the suggested improvements, I showed my classmate the updated application. They said the application looked really good and liked the new features I implemented based on their feedback.

Their feedback helped make Digital Closet more personalized, organized, visually appealing, and useful.

The updated application passed all 28 automated tests with 93% code coverage, and both GitHub workflows passed.

### Career Portfolio

Digital Closet is featured as an individual project case study in my IS218 career portfolio.

- Published portfolio: https://jec87.github.io/is218-career-portfolio/
- Portfolio repository: https://github.com/jec87/is218-career-portfolio


### Reviewer Retest Results

My classmate tested the updated application by signing in, creating and saving an outfit, signing out, and signing back in.

The reviewer successfully retrieved the previously saved outfit.

The reviewer also provided positive feedback about the newly implemented features.

Peer review evidence:
https://github.com/jec87/is218-digital-closet/issues/2


## Integrated Build

### Project Links

- Creative research site: https://jec87.github.io/is218-digital-closet/
- Repository: https://github.com/jec87/is218-digital-closet
- Peer feedback: https://github.com/jec87/is218-digital-closet/issues/2
- Career portfolio: https://jec87.github.io/is218-career-portfolio/

### What Changed

I developed Digital Closet as a personal wardrobe application using Flask and SQLite.

Users can create accounts, sign in, upload clothing photos, organize clothing into categories, create outfits, save outfits, and access their private history.

Saved results are stored on the server and associated with individual user accounts.

### Design and AI Experiment

I used AI assistance to explore wardrobe organization and interface design.

Based on classmate feedback, I improved the application by adding personal clothing uploads, expandable category folders, clothing deletion, and a Discover page.

I chose a visual wardrobe layout to make clothing organization and outfit selection easier.

### What I Checked

- 28 automated tests passed.
- 93% code coverage.
- GitHub Actions CI passed.
- Authentication and private history.
- Account updates and deletion permissions.
- Saved outfit persistence.
- Successful reviewer retest of saving an outfit and retrieving it after signing back in.

### Remaining Verification

All four required security scenarios were tested:

- Wrong password: rejected successfully.
- Second-user access: private history remains protected.
- Simulated expired session: redirects to login and preserves saved outfits.
- Repeated save request: creates duplicate outfit records. Duplicate prevention remains a future improvement.

Account settings now support username and password changes.
Password changes require the correct current password and
a new password of at least eight characters. Passwords
are stored as hashes.

Additional tests verified successful password changes,
incorrect current passwords, and short password rejection.

Latest test results:
- 33 automated tests passed.
- 94% code coverage.
- Testing completed in 9.82 seconds.

Command:
    python -m pytest -v --cov=app --cov-report=term-missing


AI-powered virtual try-on remains a planned feature.



## Hosted full application

The public demo runs this repository's Flask app at
https://jiyeonchoi.xyz/digital-closet/ through the existing portfolio server.
`wsgi.py` mounts the app at that path and sets a distinct secure session cookie.
Template navigation uses Flask URL generation so forms, images, and links work
at both the hosted prefix and the local root. The container runs Gunicorn with
a persistent SQLite volume and a stable secret managed on the server.
Accounts created locally are separate from accounts on the hosted database.
The IS373 repository's Digital Closet workflow builds and deploys this repo.
Actual hosted verification remains pending deployment.

## Photo discovery and OpenAI outfit assistant

Discover now includes six locally hosted fashion/reference photos, style filters,
source-image credits, Pinterest outfit-search links, and saved reference photos.
Images are sourced from Unsplash. Pinterest links open related searches. This
release does not import Pinterest accounts, boards, or pins.

The Outfit assistant uses OpenAI Responses with structured outfit suggestions.
It sends the current user's clothing names/categories, sample-piece labels,
and up to six recent chat messages. Clothing photos, account credentials, and
other users' records are not included in these requests. Saved suggestions pass
through the existing wardrobe validation and private history flow.

Configure `OPENAI_API_KEY` privately on the server. `OPENAI_MODEL` defaults to
`gpt-6.1-terra` and can be configured through the server environment. Chat is
limited to five requests per signed-in user per minute. Key/provider errors,
invalid model output, and unknown clothing IDs are handled explicitly.

For the existing hosted app, add `OPENAI_API_KEY` as an Actions repository secret
in jec87/is373_fall2026, then run **Deploy full Digital Closet** in that repo.
The updated workflow transfers the secret through SSH standard input and writes
it atomically to a private server env file. Existing app data and the stable
session secret use their current volume and configuration.

Original accounts, uploads, Discover saves, outfit history, and account editing
remain supported. Existing databases gain a nullable `inspiration_id` column.
This feature work used AI assistance. Live OpenAI verification requires a valid
API key with API access and billing configured on its project.


## Modern wardrobe workspace

The signed-in interface now has compact sidebar navigation and a wardrobe-first
workspace. Add clothing opens a small panel, personal uploads appear in a photo
grid, and search/category filters sit beside a live outfit-selection panel.
Sample pieces remain available in a separate expandable section. Selected
pieces persist while filtering, can be removed individually or cleared, and
save through the existing private outfit flow. Mobile navigation includes
sign out, and upload/delete forms retain their server validation and CSRF checks.

OpenAI errors now distinguish unavailable credits, invalid credentials, model
access errors, rate limits, and other service errors. The provider still needs
a successful live verification after deployment. This update used AI assistance.

## Cross-page chat and shopping references

The signed-in app now includes a floating outfit chat on every page. Recent
messages are stored privately by user ID in SQLite and reload on navigation.
The UI keeps its open/closed state in the current browser tab. A request lease
prevents overlapping replies for the same user, and navigation can recover the
result of a request already in progress. The message scroller, composer, send
button, and launcher have separate layout space.

Discover photos now open `/discover/<look_id>` pages with category-specific
links to similar retailer items. Product matches are curated alternatives,
with a suggested pairing label when a garment is outside the photo. Product
records live in `shopping.py` and were sourced through product search on
December 10, 2026. Prices are omitted. Source photos retain their credits.

The visual refinement adds an image-led outfit board, wardrobe sorting, and an
inspiration strip. Design references included Indyx, Whering, and Acloset.
The implementation uses the app's own layout and existing wardrobe workflow.
See [DESIGN-REFERENCES.md](DESIGN-REFERENCES.md) for reference links.

Local tests use a simulated provider response. The most recent live OpenAI
check received a rate-limit error, so a successful live reply remains pending.
This update used AI assistance.
