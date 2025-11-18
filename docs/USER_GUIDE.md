# 📖 Spinach Knowledge Bot - User Guide

Welcome! This guide will help you get the most out of the Spinach Knowledge Bot.

## Table of Contents

- [Getting Started](#getting-started)
- [Login](#login)
- [Asking Questions](#asking-questions)
- [Using Voice Input](#using-voice-input)
- [Uploading Images](#uploading-images)
- [Team-Specific Queries](#team-specific-queries)
- [Understanding Responses](#understanding-responses)
- [Tips & Best Practices](#tips--best-practices)
- [Troubleshooting](#troubleshooting)

---

## Getting Started

### What is Spinach Knowledge Bot?

Spinach Knowledge Bot is your AI assistant for Rezo.ai's internal operations. It helps you:

- ✅ Find answers about SOPs (Standard Operating Procedures)
- ✅ Get step-by-step instructions for tasks
- ✅ Understand team-specific processes
- ✅ Access information in multiple languages

### Accessing the Bot

1. Open the Spinach Knowledge Bot URL (provided by your admin)
2. You'll see the login screen
3. Enter your access token (get this from your team administrator)
4. Click "Login"

---

## Login

### First Time Login

1. **Get Your Access Token**
   - Contact your team administrator
   - They will provide you with a secure access token
   - Keep this token private - don't share it!

2. **Login**
   - Open Spinach Knowledge Bot
   - Enter your access token
   - Click "Login"
   - You're in! 🎉

### Security Tips

- **Keep your token private** - treat it like a password
- **Don't share your token** with others
- **Clear browser data** when using shared computers
- **Logout** when done using shared devices

---

## Asking Questions

### How to Ask Questions

1. **Type in the text box** at the bottom of the screen
2. Press **Enter** or click the **Send button** (➤)
3. Wait for the AI to respond (usually 2-5 seconds)

### Example Questions

#### Process Questions
```
How do I onboard a new client?
What's the process for handling escalations?
How do I update client information in Spinach?
```

#### Step-by-Step Instructions
```
Show me the steps to create a new ticket
How do I assign a task to another team member?
Walk me through the reporting process
```

#### Team-Specific Questions
```
What are the QA team's responsibilities?
How does the Tech team handle bug reports?
What's the Sales team's lead qualification process?
```

#### Troubleshooting
```
What do I do if a client can't access their account?
How do I resolve a payment issue?
Client is reporting incorrect data - what should I check?
```

### Multilingual Support

Ask questions in any of these languages:

**English**
```
How do I create a new project?
```

**Hindi**
```
नया प्रोजेक्ट कैसे बनाएं?
```

**Hinglish** (Mix of Hindi and English)
```
Naya project kaise create kare?
```

The bot will **respond in the same language** you used!

---

## Using Voice Input

Perfect for when you're hands-free or prefer speaking!

### How to Use Voice Input

1. Click the **🎤 microphone button** next to the send button
2. The button turns **red** when recording
3. **Speak your question** clearly
4. Click the button again to **stop recording**
5. Your speech is converted to text automatically
6. Click **Send** to submit

### Voice Input Tips

- **Speak clearly** at normal pace
- **Avoid background noise** when possible
- Works with **English, Hindi, and Hinglish**
- You can **edit the text** before sending
- If it doesn't capture correctly, just **try again**

### Example Voice Queries

- "How do I onboard a new client?"
- "Kya hai escalation process?"
- "Bug report kaise file karu?"

---

## Uploading Images

Send screenshots, diagrams, or annotated images for visual context!

### How to Upload Images

1. Click the **📷 image button** next to the send button
2. Select one or more images from your device
3. **Preview** appears above the text box
4. Type your question about the image (optional)
5. Click **Send**

### Use Cases

**Screenshots**
```
[Upload screenshot]
"What does this error message mean?"
```

**Annotated Images**
```
[Upload marked-up screenshot]
"Is this the correct flow for client onboarding?"
```

**Diagrams**
```
[Upload workflow diagram]
"Explain this process step by step"
```

**Forms**
```
[Upload form screenshot]
"Which fields are required for this form?"
```

### Image Tips

- **Supported formats**: JPG, PNG, GIF
- **Max 5 images** per message
- **Clear images work best** - avoid blurry screenshots
- **Annotate images** (arrows, highlights) for better results
- Works great with **error messages** and **UI screenshots**

---

## Team-Specific Queries

Get answers tailored to your team's processes!

### Selecting Your Team

1. Look for the **team tabs** at the top
2. Click your team name (QA, Tech, Sales, etc.)
3. See **Quick Actions** specific to your team
4. Questions will be answered with your team's context

### Quick Actions

Each team has pre-configured quick action buttons:

**Example: QA Team**
- "How do I perform regression testing?"
- "What's the bug reporting process?"
- "How do I update test cases?"

**Example: Tech Team**
- "How do I deploy to production?"
- "What's the code review process?"
- "How do I handle critical bugs?"

### Custom Questions

Even without selecting a team, the bot understands context:

```
"How does MY team handle escalations?"
"What are OUR team's KPIs?"
"Show me OUR onboarding checklist"
```

The bot uses conversation history to understand which team you're referring to!

---

## Understanding Responses

### Response Structure

Each answer includes:

1. **Main Answer**: Direct answer to your question
2. **Source Citations**: Where the information came from
   - Format: `[Source: Team Name SOP]`
3. **Step-by-Step Instructions**: When applicable
4. **Confidence Indicator**: How confident the AI is

### Example Response

```
To onboard a new client, follow these steps:

1. Create client account in Spinach
2. Set up access permissions
3. Schedule onboarding call
4. Send welcome email with credentials
5. Add to relevant Slack channels

[Source: Operations Team - Client Onboarding SOP]
[Source: Tech Team - Access Management SOP]
```

### When the Bot Doesn't Know

If the bot can't find information, it will say:

```
"I don't have enough information about this. 
Please contact the Operations team for help."
```

This is good! The bot won't make up answers.

---

## Conversation Memory

The bot remembers your conversation within the session!

### How It Works

```
You: "How do I grant client access?"
Bot: [Explains process]

You: "What if they forget their password?"
Bot: [Understands "they" refers to clients from previous message]

You: "How long does that take?"
Bot: [Knows "that" refers to password reset]
```

### Tips for Using Memory

- **Reference previous answers**: "Can you elaborate on step 3?"
- **Follow-up questions**: "What about in edge cases?"
- **Clarifications**: "What did you mean by 'approval workflow'?"

### Resetting Context

- **Refresh the page** to start a fresh conversation
- **Logout and login** to clear all history
- Each session is independent

---

## Tips & Best Practices

### For Best Results

1. **Be Specific**
   - ❌ "How do I do stuff?"
   - ✅ "How do I update client billing information?"

2. **Provide Context**
   - ❌ "It's not working"
   - ✅ "Client login is failing with error 403"

3. **Ask One Thing at a Time**
   - ❌ "How do I create, update, and delete projects, and also how do invoicing work?"
   - ✅ "How do I create a new project?" (then ask about others separately)

4. **Use Natural Language**
   - Just ask like you're talking to a colleague!
   - "Hey, how do I...?" works perfectly

5. **Include Error Messages**
   - Copy-paste error text
   - Upload error screenshots
   - Mention when it happened

### Quick Shortcuts

- **Press Enter** to send (Shift+Enter for new line)
- **Click team tabs** for quick actions
- **Use voice** when hands are busy
- **Upload images** for visual context

---

## Troubleshooting

### "Invalid authentication token"

**Solution**: 
- Check with your admin for the correct token
- Make sure you copied the entire token
- Try clearing browser cache and logging in again

### "Backend API is not available"

**Solution**:
- Check your internet connection
- Contact your admin - the server might be down
- Try refreshing the page

### Voice input not working

**Solution**:
- Allow microphone permissions in your browser
- Use Chrome or Edge (Safari not fully supported)
- Check if microphone is working in other apps
- Try refreshing the page

### Slow responses

**Solution**:
- Complex questions take longer (normal!)
- Check your internet speed
- Peak usage times may be slower
- Try simpler, more specific questions

### Bot gives wrong answer

**Solution**:
- Provide more context in your question
- Upload relevant screenshots
- Check if you're asking about the right team's process
- Report to your admin if consistently wrong

### Can't upload images

**Solution**:
- Check file format (JPG, PNG, GIF only)
- Make sure image isn't too large (< 10MB)
- Try refreshing the page
- Try a different browser

---

## Feedback

### How to Provide Feedback

After each response, you'll see feedback buttons:

- **👍 Helpful** - Answer was accurate and useful
- **👎 Not Helpful** - Answer was wrong or not useful
- **⭐ Rating** - Rate the response 1-5 stars
- **💬 Comment** - Add detailed feedback

### What Happens with Feedback?

Your feedback helps:
- Improve the bot's accuracy
- Identify gaps in knowledge
- Prioritize SOP updates
- Track team satisfaction

---

## Privacy & Data

### What Gets Logged?

- Your questions
- Bot responses
- Feedback ratings
- Usage statistics

### What Doesn't Get Logged?

- Your access token (stored securely)
- Personal information beyond what you share in questions
- Browser activity outside the bot

### Data Retention

- Conversation history: Session only (cleared on logout)
- Feedback: Stored for analysis
- Logs: Retained for 90 days

---

## Getting Help

### Still Need Help?

1. **Check other docs**:
   - [README.md](README.md) - Setup and installation
   - [DEPLOYMENT.md](DEPLOYMENT.md) - Deployment guides
   - [ARCHITECTURE.md](ARCHITECTURE.md) - Technical details

2. **Contact your admin**:
   - Request access token
   - Report technical issues
   - Suggest improvements

3. **Provide detailed info**:
   - What you were trying to do
   - Error messages (screenshot or text)
   - When it happened
   - What browser you're using

---

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Enter` | Send message |
| `Shift + Enter` | New line in text box |
| `Ctrl/Cmd + K` | Focus on input (future) |

---

## FAQs

**Q: Can I access the bot on mobile?**
A: Yes! The bot works on mobile browsers.

**Q: Is my data private?**
A: Yes, conversations are not shared with others.

**Q: Can I ask about confidential information?**
A: The bot only knows what's in the SOPs. Ask your team for confidential matters.

**Q: How often is the knowledge updated?**
A: SOPs are updated regularly by your admin team.

**Q: Can I use the bot offline?**
A: No, you need an internet connection.

**Q: Is there a query limit?**
A: No hard limits, but be reasonable! It's for work use.

---

Happy chatting with Spinach! 🥬
