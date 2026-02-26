(function bootstrapChat() {
  const chatWindow = document.getElementById("chatWindow");
  const chatForm = document.getElementById("chatForm");
  const messageInput = document.getElementById("messageInput");
  const sessionId = `session-${Date.now()}`;
  const canUseRandomUUID =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function";

  function appendMessage(role, text) {
    const bubble = document.createElement("div");
    bubble.className = `message ${role}`;
    bubble.textContent = text;
    chatWindow.appendChild(bubble);
    chatWindow.scrollTop = chatWindow.scrollHeight;
  }

  async function sendMessage(text) {
    const messageId = canUseRandomUUID
      ? crypto.randomUUID()
      : `msg-${Date.now()}-${Math.floor(Math.random() * 1000000)}`;

    const payload = {
      sessionId,
      messages: [
        {
          type: "unstructured",
          unstructured: {
            id: messageId,
            text,
            timestamp: new Date().toISOString(),
          },
        },
      ],
    };

    const response = await fetch(window.APP_CONFIG.apiUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      throw new Error(`API failed: ${response.status}`);
    }

    const body = await response.json();
    const textReply =
      body?.messages?.[0]?.unstructured?.text ||
      "Sorry, I could not process that right now.";

    appendMessage("bot", textReply);
  }

  chatForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const text = messageInput.value.trim();
    if (!text) return;

    appendMessage("user", text);
    messageInput.value = "";

    try {
      await sendMessage(text);
    } catch (error) {
      appendMessage("bot", "Error contacting chatbot API.");
      console.error(error);
    }
  });

  appendMessage("bot", "Hi there, how can I help?");
})();
