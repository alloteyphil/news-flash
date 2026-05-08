import { useState } from "react";
import type { FormEvent } from "react";

type FeedFormProps = {
  disabled?: boolean;
  onSubmit: (payload: { url: string; title?: string }) => Promise<void>;
};

export function FeedForm({ disabled = false, onSubmit }: FeedFormProps) {
  const [url, setUrl] = useState("");
  const [title, setTitle] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (!url.trim()) {
      setError("Feed URL is required.");
      return;
    }
    setIsSubmitting(true);
    try {
      await onSubmit({
        url: url.trim(),
        title: title.trim() || undefined,
      });
      setUrl("");
      setTitle("");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Failed to add feed.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form className="feed-form" onSubmit={handleSubmit}>
      <h3>Add feed</h3>
      <label>
        Feed URL
        <input
          type="url"
          placeholder="https://example.com/rss.xml"
          value={url}
          onChange={(event) => setUrl(event.target.value)}
          disabled={disabled || isSubmitting}
          required
        />
      </label>
      <label>
        Optional title
        <input
          type="text"
          placeholder="Example feed"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          disabled={disabled || isSubmitting}
        />
      </label>
      {error ? <p className="error">{error}</p> : null}
      <button type="submit" disabled={disabled || isSubmitting}>
        {isSubmitting ? "Adding..." : "Add feed"}
      </button>
    </form>
  );
}
