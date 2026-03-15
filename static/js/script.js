// JavaScript for AI Counsellor
console.log("AI Counsellor loaded");

const chatForm = document.getElementById('chat-form');
const chatMessages = document.getElementById('chat-messages');

const state = {
    step: 0,
    name: '',
    marks: '',
    interests: '',
    stream: '',
    location: ''
};

function botMessage(text) {
    chatMessages.innerHTML += `<div class='alert alert-info'>Counsellor: ${text}</div>`;
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function userMessage(text) {
    chatMessages.innerHTML += `<div class='alert alert-secondary'>You: ${text}</div>`;
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function nextQuestion() {
    switch (state.step) {
        case 0:
            botMessage('Hello! I am your AI career chatbot. What is your name?');
            break;
        case 1:
            botMessage(`Nice to meet you, ${state.name}! What score did you get (0-100)?`);
            break;
        case 2:
            botMessage('Great. Tell me your key interests (e.g., coding, data analysis, security).');
            break;
        case 3:
            botMessage('Which stream do you prefer? (e.g., Computer Science, Data Science, Cyber Security)');
            break;
        case 4:
            botMessage('Which location do you prefer for colleges? (e.g., Hyderabad, Delhi, Mumbai)');
            break;
        case 5:
            botMessage('Thanks! Let me find the best course and colleges for you...');
            break;
        default:
            break;
    }
}

async function queryBackend() {
    const payload = {
        name: state.name,
        marks: state.marks,
        interests: state.interests,
        stream: state.stream,
        location: state.location,
        message: state.message || ''
    };

    const res = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    const data = await res.json();
    if (res.ok) {
        botMessage(data.reply);
        if (data.colleges && data.colleges.length) {
            const list = data.colleges.map(c => `- ${c.college} (NIRF ${c.nirf_rank})`).join('<br>');
            botMessage('Top colleges based on your profile:<br>' + list);
        }
        return { success: true, data };
    } else {
        botMessage(data.reply || 'Please provide more details.');
        return { success: false, data };
    }
}

if (chatForm) {
    nextQuestion();

    chatForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const messageInput = document.getElementById('chat-message');
        const text = messageInput.value.trim();
        if (!text) return;

        userMessage(text);
        state.message = text;

        if (state.step === 0) {
            // Try to resolve via free-text query first
            const result = await queryBackend();
            if (result.success && result.data && result.data.colleges) {
                // full profile got suggestion, reset flow
                state.step = 0;
                state.name = '';
                state.marks = '';
                state.interests = '';
                state.stream = '';
                state.location = '';
                nextQuestion();
            } else {
                // continue guided data input path
                state.name = text;
                state.step = 1;
                nextQuestion();
            }
        } else if (state.step === 1) {
            const marks = parseInt(text, 10);
            if (Number.isNaN(marks) || marks < 0 || marks > 100) {
                botMessage('Enter a numeric score from 0 to 100.');
            } else {
                state.marks = marks;
                state.step = 2;
                nextQuestion();
            }
        } else if (state.step === 2) {
            state.interests = text;
            state.step = 3;
            nextQuestion();
        } else if (state.step === 3) {
            state.stream = text;
            state.step = 4;
            nextQuestion();
        } else if (state.step === 4) {
            state.location = text;
            state.step = 5;
            botMessage('Thanks! searching…');
            const result = await queryBackend();
            if (result.success) {
                state.step = 0;
                state.name = '';
                state.marks = '';
                state.interests = '';
                state.stream = '';
                state.location = '';
                nextQuestion();
            } else {
                botMessage('Please correct the input or provide more details.');
            }
        }

        messageInput.value = '';
    });
}