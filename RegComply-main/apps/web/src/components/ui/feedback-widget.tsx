"use client";
import { useState } from "react";
import { usePathname } from "next/navigation";
import { MessageCircle, X, Send, Loader2, Check } from "lucide-react";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

export function FeedbackWidget() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState("");
  const [type, setType] = useState("general");
  const [rating, setRating] = useState<number | null>(null);
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim()) return;

    setSending(true);
    try {
      await api.submitFeedback({
        page: pathname,
        feedback_type: type,
        message: message.trim(),
        rating,
      });
      setSent(true);
      setMessage("");
      setRating(null);
      setTimeout(() => { setSent(false); setOpen(false); }, 2000);
    } catch {
      // ignore
    } finally {
      setSending(false);
    }
  };

  return (
    <>
      {/* Trigger button */}
      <button
        onClick={() => setOpen(!open)}
        className={cn(
          "fixed bottom-6 right-6 z-50 h-12 w-12 rounded-full shadow-lg flex items-center justify-center transition-all",
          open ? "bg-slate-700 hover:bg-slate-600" : "bg-blue-600 hover:bg-blue-700"
        )}
        aria-label={open ? "Close feedback" : "Send feedback"}
      >
        {open ? <X className="h-5 w-5 text-white" /> : <MessageCircle className="h-5 w-5 text-white" />}
      </button>

      {/* Feedback panel */}
      {open && (
        <div className="fixed bottom-20 right-6 z-50 w-80 bg-slate-900 border border-slate-800 rounded-xl shadow-xl">
          <div className="p-4 border-b border-slate-800">
            <h3 className="text-sm font-semibold text-white">Send Feedback</h3>
            <p className="text-xs text-slate-400 mt-0.5">Help us improve RegComply</p>
          </div>

          {sent ? (
            <div className="p-6 text-center">
              <Check className="h-8 w-8 text-emerald-400 mx-auto mb-2" />
              <p className="text-sm text-white">Thank you for your feedback!</p>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="p-4 space-y-3">
              {/* Type */}
              <div className="flex gap-1">
                {["general", "bug", "feature", "question"].map((t) => (
                  <button
                    key={t}
                    type="button"
                    onClick={() => setType(t)}
                    className={cn(
                      "px-2.5 py-1 rounded text-xs font-medium transition-colors",
                      type === t
                        ? "bg-blue-500/20 text-blue-400"
                        : "bg-slate-800 text-slate-400 hover:text-white"
                    )}
                  >
                    {t.charAt(0).toUpperCase() + t.slice(1)}
                  </button>
                ))}
              </div>

              {/* Message */}
              <textarea
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="What's on your mind?"
                rows={3}
                className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-white text-sm placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
                required
              />

              {/* Rating */}
              <div className="flex items-center gap-2">
                <span className="text-xs text-slate-500">Rating:</span>
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    key={n}
                    type="button"
                    onClick={() => setRating(rating === n ? null : n)}
                    className={cn(
                      "h-7 w-7 rounded text-xs font-medium transition-colors",
                      rating === n
                        ? "bg-blue-500 text-white"
                        : "bg-slate-800 text-slate-400 hover:text-white"
                    )}
                  >
                    {n}
                  </button>
                ))}
              </div>

              <button
                type="submit"
                disabled={sending || !message.trim()}
                className="w-full flex items-center justify-center gap-2 px-3 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
              >
                {sending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                Send Feedback
              </button>
            </form>
          )}
        </div>
      )}
    </>
  );
}
