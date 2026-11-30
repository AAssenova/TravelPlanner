import { FormEvent, useEffect, useState } from "react";
import { BookOpen, Calculator, LoaderCircle, MessageCircle, RotateCcw, Send } from "lucide-react";
import { askKnowledgeQuestion, getKnowledgeStatus } from "../api";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  sources?: { file: string; page: number }[];
  toolUsage?: string[];
  calculation?: string | null;
};

const STORAGE_KEY = "travelmind-course-thread";
const examples = [
  "What is short-term memory in LangGraph?",
  "How does a checkpointer use thread IDs?",
  "Explain the human-in-the-loop interrupt and resume flow.",
  "What is the difference between in-memory and persistent checkpoints?",
  "Calculate 12 * 8 and explain what the slides say about memory.",
];

function createThreadId() {
  return crypto.randomUUID();
}

export default function KnowledgePage() {
  const [threadId, setThreadId] = useState(() => localStorage.getItem(STORAGE_KEY) || createThreadId());
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [sourceStatus, setSourceStatus] = useState<Awaited<ReturnType<typeof getKnowledgeStatus>> | null>(null);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, threadId);
  }, [threadId]);

  useEffect(() => {
    getKnowledgeStatus().then(setSourceStatus).catch(() => setError("Could not check the PDF knowledge source."));
  }, []);

  const ask = async (event?: FormEvent, text = question) => {
    event?.preventDefault();
    const trimmed = text.trim();
    if (!trimmed || busy) return;
    setError("");
    setQuestion("");
    setMessages((items) => [...items, { role: "user", content: trimmed }]);
    setBusy(true);
    try {
      const result = await askKnowledgeQuestion({ thread_id: threadId, question: trimmed });
      setMessages((items) => [...items, {
        role: "assistant",
        content: result.answer,
        sources: result.sources,
        toolUsage: result.tool_usage,
        calculation: result.calculation,
      }]);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "The course assistant could not answer this question.");
    } finally {
      setBusy(false);
    }
  };

  const newConversation = () => {
    setThreadId(createThreadId());
    setMessages([]);
    setError("");
  };

  return (
    <main className="knowledge-shell">
      <section className="knowledge-heading">
        <span className="eyebrow"><BookOpen size={15} /> Document-grounded AI helper</span>
        <h1>Ask about AI concepts</h1>
        <p>This study helper searches the selected LangChain memory and human-in-the-loop lecture PDF. It is separate from trip recommendations.</p>
        <div className="knowledge-status">
          <span className={sourceStatus?.available ? "status-dot ready" : "status-dot"} />
          {sourceStatus
            ? sourceStatus.available
              ? `PDF ready: ${sourceStatus.file_name}`
              : `PDF not mounted: ${sourceStatus.file_name}`
            : "Checking PDF source…"}
          <span className="knowledge-model">
            {sourceStatus?.llm_enabled
              ? `Answer model: ${sourceStatus.llm_provider}`
              : "No LLM configured; answers will show retrieved passages"}
          </span>
        </div>
      </section>

      <section className="knowledge-panel">
        <div className="knowledge-toolbar">
          <div><MessageCircle size={17} /> Follow-up memory is tied to this conversation</div>
          <button type="button" className="secondary" onClick={newConversation}><RotateCcw size={15} /> New conversation</button>
        </div>

        {messages.length === 0 && (
          <div className="knowledge-welcome">
            <h2>Ask a question grounded in the lecture</h2>
            <p>Answers include page references. For arithmetic questions, ask explicitly to calculate an expression to use the calculator tool.</p>
            <div className="question-examples">
              {examples.map((item) => <button key={item} type="button" onClick={() => ask(undefined, item)}>{item}</button>)}
            </div>
          </div>
        )}

        <div className="chat-messages">
          {messages.map((message, index) => (
            <article className={`chat-message ${message.role}`} key={`${threadId}-${index}`}>
              <span className="chat-role">{message.role === "user" ? "You" : "Course assistant"}</span>
              <p>{message.content}</p>
              {message.sources && message.sources.length > 0 && (
                <div className="chat-meta">
                  <b>PDF sources:</b> {message.sources.map((source) => `${source.file}, page ${source.page}`).join(" · ")}
                </div>
              )}
              {message.toolUsage && (
                <div className="chat-meta">
                  <b>Tools used:</b> {message.toolUsage.join(" + ")}
                  {message.calculation !== null && message.calculation !== undefined && <> · Result: {message.calculation}</>}
                </div>
              )}
            </article>
          ))}
          {busy && <div className="chat-loading"><LoaderCircle size={17} className="spin" /> Searching the PDF and preparing an answer…</div>}
        </div>
        {error && <div className="error">{error}</div>}
        <form className="chat-form" onSubmit={(event) => ask(event)}>
          <textarea
            aria-label="Ask about the lecture PDF"
            placeholder="Ask a question about memory, checkpoints, or human review…"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            rows={2}
          />
          <button className="primary" disabled={busy || !question.trim()}><Send size={17} /> Ask</button>
        </form>
        <div className="knowledge-footnote"><Calculator size={14} /> A calculator is used only when your question explicitly asks for a calculation.</div>
      </section>
    </main>
  );
}
