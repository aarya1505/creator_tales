import os
import json
import logging
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
_client = genai.Client(api_key=api_key)

def get_client():
    global _client
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None
    if _client is None:
        _client = genai.Client(api_key=api_key)
    return _client


def check_api_key():
    return os.environ.get("GEMINI_API_KEY") is not None


def generate_linkedin_post(topic, niche, tone, length, include_carousel=False):
    length_guide = {
        'short': '50-100 words',
        'medium': '150-250 words',
        'long': '300-500 words'
    }
    
    prompt = f"""You are an expert LinkedIn content strategist. Generate a high-performing LinkedIn post.

Topic: {topic}
Niche/Industry: {niche}
Tone: {tone}
Target Length: {length_guide.get(length, '150-250 words')}

Create a LinkedIn post with the following structure:

1. HOOK (First 2-3 lines that grab attention - this appears before "...see more")
2. BODY (Main content with insights, story, or value)
3. CTA (Call-to-action to encourage engagement)

{'Also provide a 5-slide carousel outline based on this topic.' if include_carousel else ''}

Format your response as JSON with the following structure:
{{
    "hook": "The attention-grabbing opening lines",
    "body": "The main content of the post",
    "cta": "The call-to-action",
    "full_post": "The complete post ready to copy",
    "carousel": ["Slide 1 content", "Slide 2 content", ...] (only if carousel requested)
}}

Make the content:
- Authentic and personal
- Value-driven with actionable insights
- Formatted with line breaks for readability
- Include relevant emojis sparingly
- Optimized for LinkedIn's algorithm"""

    try:
        client = get_client()
        if client is None:
            return {
                "error": "API key not configured. Please add your Gemini API key.",
                "hook": "API key required",
                "body": "",
                "cta": "",
                "full_post": "Please configure your Gemini API key to use AI features."
            }
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        
        if response.text:
            result = json.loads(response.text)
            return result
    except Exception as e:
        logging.error(f"Error generating post: {e}")
        return {
            "error": str(e),
            "hook": "Error generating content. Please try again.",
            "body": "",
            "cta": "",
            "full_post": "Error generating content. Please try again."
        }


def rewrite_content(original_content, target_tone):
    prompt = f"""You are a LinkedIn content optimization expert. Rewrite the following content to be more engaging and professional for LinkedIn.

Original Content:
{original_content}

Target Tone: {target_tone}

Rewrite this content with:
1. A strong hook that grabs attention
2. Clear structure with line breaks
3. Professional yet authentic voice
4. Improved clarity and impact
5. LinkedIn-optimized formatting
6. Appropriate use of emojis (sparingly)

Format your response as JSON:
{{
    "rewritten_content": "The fully rewritten content",
    "improvements_made": ["List of improvements made"],
    "engagement_tips": ["Tips for better engagement"]
}}"""

    try:
        client = get_client()
        if client is None:
            return {
                "error": "API key not configured. Please add your Gemini API key.",
                "rewritten_content": "Please configure your Gemini API key to use AI features.",
                "improvements_made": [],
                "engagement_tips": []
            }
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        
        if response.text:
            return json.loads(response.text)
    except Exception as e:
        logging.error(f"Error rewriting content: {e}")
        return {
            "error": str(e),
            "rewritten_content": "Error rewriting content. Please try again.",
            "improvements_made": [],
            "engagement_tips": []
        }

def generate_carousel(topic, niche, num_slides=5, style='educational'):

    style_instructions = {
        'educational': 'Teach a concept step-by-step with clear explanations.',
        'storytelling': 'Tell a compelling story with beginning, middle, end, and lesson.',
        'listicle': 'Present tips/hacks in a numbered list format with quick takeaways.',
        'case_study': 'Share a real-world example with problem, approach, results, and lessons.',
        'comparison': 'Compare two approaches/tools/methods showing pros, cons, and verdict.'
    }
    
    style_instruction = style_instructions.get(style, style_instructions['educational'])
    
    # Slide structure templates
    structures = {
        2: "Hook (attention-grabbing) → CTA (clear next step)",
        3: "Hook → Main Point (core value) → CTA",
        4: "Hook → Problem → Solution → CTA",
        5: "Hook → Context/Problem → Insight/Framework → Solution/Example → CTA",
        6: "Hook → Problem → Step 1 → Step 2 → Step 3 → CTA",
        7: "Hook → Day 1 → Day 2 → Day 3 → Day 4 → Day 5 → CTA (weekly framework)",
        8: "Hook → Context → Point 1 → Point 2 → Point 3 → Point 4 → Summary → CTA",
        9: "Hook → Problem → Point 1 → Point 2 → Point 3 → Point 4 → Point 5 → Summary → CTA",
        10: "Hook → Intro → Point 1 → Point 2 → Point 3 → Point 4 → Point 5 → Point 6 → Summary → CTA"
    }
    
    structure_guide = structures.get(num_slides, structures[5])
    
    # Build slide JSON structure for prompt
    slides_json = ",\n        ".join([
        f'{{"slide_number": {i+1}, "type": "Slide {i+1}", "headline": "...", "content": "...", "design_tip": "...", "visual_suggestion": "..."}}'
        for i in range(num_slides)
    ])

    prompt = f"""You are a LinkedIn carousel content expert. Create a compelling {num_slides}-slide carousel.

TOPIC: {topic}
NICHE/INDUSTRY: {niche}
STYLE: {style.title()} — {style_instruction}
STRUCTURE: {structure_guide}

REQUIREMENTS:
1. First slide MUST be a hook (attention-grabbing question, bold statement, or compelling stat)
2. Last slide MUST have a clear CTA (follow, comment, share, DM, visit link)
3. Middle slides should follow the structure: {structure_guide}
4. Each slide should be:
   - Scannable in 2-3 seconds
   - Max 40 words of content
   - Visually describable (icons, colors, layout suggestions)
   - Value-packed (actionable insight or takeaway)

FORMAT YOUR RESPONSE AS JSON:
{{
    "title": "Compelling carousel title (under 60 chars)",
    "slides": [
        {slides_json}
    ],
    "caption": "3-5 sentence LinkedIn caption that complements the carousel (include a hook, context, and CTA)",
    "hashtags": ["#RelevantHashtag1", "#RelevantHashtag2", "#RelevantHashtag3", "#RelevantHashtag4", "#RelevantHashtag5"]
}}

SLIDE CONTENT TIPS:
- Slide 1: Use numbers, questions, or bold claims (e.g., "97% of people ignore this", "Why your [X] is failing")
- Middle slides: One clear point per slide with 2-3 bullet points or a short paragraph
- Last slide: "Want more tips like this? → Follow me for daily [topic] insights"
- Design tips: Suggest colors, icons, layouts (e.g., "Use arrows", "Add icon of lightbulb", "Bold the number")
- Visual suggestions: Describe what image/graphic would enhance the slide

Make it {style} style — {style_instruction}"""

    try:
        client = get_client()
        if client is None:
            return {
                "error": "API key not configured. Please add your Gemini API key to use AI features.",
                "title": "API Configuration Required",
                "slides": [],
                "caption": ""
            }
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.8  # More creative for carousel ideas
            )
        )
        
        if response.text:
            result = json.loads(response.text)
            
            # Validate slide count matches request
            if len(result.get('slides', [])) != num_slides:
                logging.warning(f"AI generated {len(result.get('slides', []))} slides but {num_slides} were requested")
            
            return result
            
    except json.JSONDecodeError as e:
        logging.error(f"JSON parsing error in carousel generation: {e}")
        return {
            "error": "Failed to parse AI response. Please try again.",
            "title": "Parsing Error",
            "slides": [],
            "caption": ""
        }
    except Exception as e:
        logging.error(f"Error generating carousel: {e}")
        return {
            "error": str(e),
            "title": "Error Generating Carousel",
            "slides": [],
            "caption": ""
        }

def optimize_profile(about, headline, experience, skills, target_role='', industry='', include_ssi=True):
    score_breakdown = {
        'Headline': 80 if headline else 20,
        'About': min(len(about or '') // 26, 100),  # 2600 chars = 100%
        'Experience': 80 if experience else 20,
        'Skills': min(len((skills or '').split(',')) * 10, 100)
    }
    overall_score = int(sum(score_breakdown.values()) / len(score_breakdown))
    
    role_context = f"\nTarget Role: {target_role}" if target_role else ""
    industry_context = f"\nIndustry/Niche: {industry}" if industry else ""

    prompt = f"""You are a LinkedIn profile optimization expert and career coach. Analyze and dramatically improve the following profile sections.

CURRENT PROFILE:
━━━━━━━━━━━━━━━━
Headline: {headline if headline else 'Not provided'}
About: {about if about else 'Not provided'}
Experience: {experience if experience else 'Not provided'}
Skills: {skills if skills else 'Not provided'}{role_context}{industry_context}

YOUR TASK:
Transform this profile to maximize visibility, credibility, and engagement on LinkedIn.

OPTIMIZATION REQUIREMENTS:
1. **Keyword Optimization**: Include high-value keywords for LinkedIn search ranking
2. **Value Proposition**: Make it crystal clear what value this person brings
3. **Storytelling**: Engage the reader emotionally (especially in About section)
4. **Quantifiable Results**: Add placeholders like "[X% increase]" where metrics should go
5. **STAR Method for Experience**: Situation → Task → Action → Result
6. **SEO**: Optimize for recruiter and client searches
7. **Call-to-Action**: Clear next steps for profile visitors

FORMAT YOUR RESPONSE AS JSON:
{{
    "optimized_about": "Completely rewritten About section (max 2600 chars). Structure: Hook (who you are) → Story (your journey) → Skills/Expertise → What you offer → CTA (how to connect). Make it warm, human, and searchable.",
    
    "headline_variations": [
        "Variation 1: Keyword-rich SEO optimized",
        "Variation 2: Value proposition focused",
        "Variation 3: Achievement/result focused",
        "Variation 4: Niche authority positioning",
        "Variation 5: Problem-solver angle"
    ],
    
    "optimized_experience": "Rewritten experience using STAR method. Format: **Situation**: context, **Task**: challenge, **Action**: what you did (3-4 bullet points), **Result**: measurable outcomes. Use action verbs (Led, Drove, Increased, Reduced, Built, Launched, etc.)",
    
    "skills_suggestions": ["10-15 relevant skills to add, mix of technical and soft skills, prioritize high-demand skills for {target_role or 'their field'}"],
    
    "keyword_suggestions": ["15 high-value SEO keywords to naturally incorporate throughout profile - job titles, technologies, methodologies, industries, certifications"],
    
    "visual_suggestions": [
        "Profile photo tip 1",
        "Profile photo tip 2",
        "Banner/background image suggestion",
        "Overall visual branding tip"
    ],
    
    "profile_tips": [
        "Tip 1: Specific actionable advice",
        "Tip 2: Engagement strategy",
        "Tip 3: Content posting recommendation",
        "Tip 4: Network building tactic",
        "Tip 5: Profile feature to leverage"
    ]
    {', "ssi_tips": ["SSI tip 1", "SSI tip 2", "SSI tip 3", "SSI tip 4", "SSI tip 5"]' if include_ssi else ''}
}}

SSI TIPS (if included): Cover the 4 pillars of LinkedIn's Social Selling Index:
1. Establish your professional brand
2. Find the right people
3. Engage with insights
4. Build relationships

Make every word count. Be specific, actionable, and results-oriented."""

    try:
        client = get_client()
        if client is None:
            return {
                "error": "API key not configured. Please add your Gemini API key.",
                "profile_score": {"overall": 0, "breakdown": {}},
                "optimized_about": "",
                "headline_variations": [],
                "optimized_experience": "",
                "skills_suggestions": [],
                "profile_tips": [],
                "keyword_suggestions": [],
                "visual_suggestions": [],
                "ssi_tips": []
            }
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.7
            )
        )
        
        if response.text:
            result = json.loads(response.text)
            
            # Add profile score to result
            result['profile_score'] = {
                'overall': overall_score,
                'breakdown': score_breakdown
            }
            
            return result
            
    except json.JSONDecodeError as e:
        logging.error(f"JSON parsing error in profile optimization: {e}")
        return {
            "error": "Failed to parse AI response. Please try again.",
            "profile_score": {"overall": overall_score, "breakdown": score_breakdown},
            "optimized_about": "",
            "headline_variations": [],
            "optimized_experience": "",
            "skills_suggestions": [],
            "profile_tips": [],
            "keyword_suggestions": [],
            "visual_suggestions": [],
            "ssi_tips": []
        }
    except Exception as e:
        logging.error(f"Error optimizing profile: {e}")
        return {
            "error": str(e),
            "profile_score": {"overall": overall_score, "breakdown": score_breakdown},
            "optimized_about": "",
            "headline_variations": [],
            "optimized_experience": "",
            "skills_suggestions": [],
            "profile_tips": [],
            "keyword_suggestions": [],
            "visual_suggestions": [],
            "ssi_tips": []
        }

def generate_networking_message(message_type, tone, context, recipient_info):
    message_templates = {
        'recruiter_outreach': 'Reaching out to a recruiter about job opportunities',
        'referral_request': 'Asking someone for a referral to a company',
        'alumni_networking': 'Connecting with alumni for networking',
        'thank_you': 'Thank you message after an interview',
        'follow_up': 'Following up after initial contact or interview',
        'client_pitch': 'Pitching services to a potential client'
    }
    
    prompt = f"""You are a LinkedIn networking expert. Generate a personalized outreach message.

Message Type: {message_templates.get(message_type, message_type)}
Tone: {tone}
Context/Goal: {context if context else 'General networking'}
Recipient Information: {recipient_info if recipient_info else 'Not specified'}

Create a message that:
1. Has a personalized opening (not generic)
2. Shows genuine interest or value
3. Is concise (under 300 characters for connection requests, under 500 for InMail)
4. Has a clear but soft call-to-action
5. Avoids being salesy or pushy

Format your response as JSON:
{{
    "subject_line": "For InMail (optional)",
    "message": "The full message",
    "connection_note": "Shorter version for connection request (under 300 chars)",
    "follow_up_message": "Suggested follow-up if no response",
    "personalization_tips": ["Tips to further personalize"],
    "what_not_to_do": ["Common mistakes to avoid"]
}}"""

    try:
        client = get_client()
        if client is None:
            return {
                "error": "API key not configured. Please add your Gemini API key.",
                "message": "Please configure your Gemini API key to use AI features.",
                "connection_note": "",
                "follow_up_message": "",
                "personalization_tips": [],
                "what_not_to_do": []
            }
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        
        if response.text:
            return json.loads(response.text)
    except Exception as e:
        logging.error(f"Error generating message: {e}")
        return {
            "error": str(e),
            "message": "Error generating message. Please try again.",
            "connection_note": "",
            "follow_up_message": "",
            "personalization_tips": [],
            "what_not_to_do": []
        }


def generate_smart_calendar(name, goal, industry, experience_level, tone, posts_per_week, duration):
    from datetime import datetime, timedelta
    try:
        import pytz
        ist = pytz.timezone('Asia/Kolkata')
        today = datetime.now(ist)
    except ImportError:
        today = datetime.now()

    weeks = 4 if duration == 'monthly' else 1
    total_posts = posts_per_week * weeks

    days_until_monday = (7 - today.weekday()) % 7
    if days_until_monday == 0:
        days_until_monday = 7
    start_date = today + timedelta(days=days_until_monday)

    if posts_per_week == 1:
        day_offsets = [0]                   
    elif posts_per_week == 2:
        day_offsets = [0, 3]                 
    elif posts_per_week == 3:
        day_offsets = [0, 2, 4]             
    elif posts_per_week == 4:
        day_offsets = [0, 1, 3, 4]           
    else:
        day_offsets = [0, 1, 2, 3, 4]       

    scheduled_dates = []
    days_of_week    = []
    for week in range(weeks):
        for offset in day_offsets:
            d = start_date + timedelta(weeks=week, days=offset)
            scheduled_dates.append(d.strftime('%Y-%m-%d'))
            days_of_week.append(d.strftime('%A'))

    dates_list = "\n".join(
        f"  Post {i+1}: {scheduled_dates[i]} ({days_of_week[i]})"
        for i in range(len(scheduled_dates))
    )

    prompt = f"""You are an advanced LinkedIn content strategist, personal branding coach, and productivity assistant.
Your task is to plan, monitor, and recover LinkedIn posting activity for the user.

====================
CURRENT DATE & TIME (IST)
====================
Today: {today.strftime('%B %d, %Y')} ({today.strftime('%A')}) at {today.strftime('%I:%M %p')} IST
Calendar starts from: {start_date.strftime('%B %d, %Y')} ({start_date.strftime('%A')})

====================
EXACT POST DATES — USE THESE EXACTLY, DO NOT CHANGE THEM
====================
{dates_list}

====================
USER DETAILS
====================
- Name: {name}
- Goal: {goal}
- Industry: {industry}
- Experience level: {experience_level}
- Preferred tone: {tone}
- Posting frequency: {posts_per_week} posts per week
- Duration: {duration}

====================
TASKS
====================
TASK 1: SMART CONTENT CALENDAR
Create a smart LinkedIn posting calendar optimized for engagement.
Rules:
1. Use a balanced mix of post types:
   - Storytelling
   - Carousel
   - Educational / Tips
   - Personal insight
   - Industry opinion / Case study
2. Use ONLY the exact dates listed above. Do NOT use any other dates.
3. Assign optimal posting times (e.g., 9:00 AM, 12:00 PM, 2:30 PM, 6:00 PM).
   Write times as plain "9:00 AM" — do NOT add "IST" or any timezone suffix.
4. Avoid repetitive or generic topics.
5. Align content strictly with the user's goal and industry.

For each post include:
- date: exact date from the list above (YYYY-MM-DD)
- day: day name (Monday, Tuesday, etc.)
- time: posting time — plain format only, e.g. "9:00 AM"
- post_type: type of post
- topic: post topic
- idea: one-line post idea

Generate exactly {total_posts} posts using the {total_posts} dates listed above.

--------------------
TASK 2: EMAIL REMINDER CONTENT
For every scheduled post, generate a friendly reminder email.
Rules:
- Professional but motivating tone
- Encourage consistency
- No guilt or pressure

--------------------
TASK 3: MISSED POST DETECTION RESPONSE
If a post is missed, generate:
1. A reassuring missed-post alert email
2. A short recovery message encouraging instant action
Tone:
- Supportive
- Non-judgmental
- Confidence-boosting

--------------------
TASK 4: QUICK AUTO-GENERATED RECOVERY POST
Generate a short LinkedIn post template if the user misses a scheduled post.
Rules:
- Maximum 120 words
- Strong hook in first 2 lines
- Natural and human tone
- End with a light CTA
- Maximum 3 hashtags

====================
OUTPUT FORMAT (STRICT JSON)
====================
{{
  "calendar": [
    {{
      "date": "YYYY-MM-DD",
      "day": "Monday",
      "time": "9:00 AM",
      "post_type": "Story / Carousel / Tip / Case Study",
      "topic": "Post topic",
      "idea": "One-line post idea"
    }}
  ],
  "email_templates": {{
    "scheduled_reminder": {{
      "subject": "Email subject",
      "body": "Email body"
    }},
    "missed_post_alert": {{
      "subject": "Email subject",
      "body": "Email body"
    }}
  }},
  "missed_post_recovery": {{
    "quick_post": "Generated LinkedIn post content template"
  }}
}}

Make the calendar strategic, personalized, and highly actionable."""

    try:
        client = get_client()
        if client is None:
            return {
                "error": "API key not configured. Please add your Gemini API key.",
                "calendar": [],
                "email_templates": {},
                "missed_post_recovery": {}
            }

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.8
            )
        )

        if response.text:
            result = json.loads(response.text)

            if 'calendar' in result and isinstance(result['calendar'], list):
                for i, post in enumerate(result['calendar']):
                    if 'time' in post:
                        post['time'] = post['time'].replace(' IST', '').replace('IST', '').strip()

                    if 'date' in post and i < len(scheduled_dates):
                        try:
                            post_date = datetime.strptime(post['date'], '%Y-%m-%d')
                            if post_date.year < 2026:
                                post['date'] = scheduled_dates[i]
                                post['day']  = days_of_week[i]
                                logging.warning(f"Auto-corrected date for post {i+1}: {post['date']}")
                        except ValueError:
                            post['date'] = scheduled_dates[i]
                            post['day']  = days_of_week[i]

            return result

    except Exception as e:
        logging.error(f"Error generating smart calendar: {e}")
        return {
            "error": str(e),
            "calendar": [],
            "email_templates": {},
            "missed_post_recovery": {}
        }


