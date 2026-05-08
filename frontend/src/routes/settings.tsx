import { useState } from "react";
import type { FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createFeed,
  createTopic,
  deleteFeed,
  deleteTopic,
  listFeeds,
  listTopics,
} from "../api/client";
import { FeedForm } from "../components/FeedForm";
import { queryKeys } from "../queryKeys";

export function SettingsPage() {
  const queryClient = useQueryClient();
  const topicsQuery = useQuery({
    queryKey: queryKeys.topics,
    queryFn: listTopics,
  });
  const [selectedTopicId, setSelectedTopicId] = useState<number | null>(null);
  const [newTopicName, setNewTopicName] = useState("");
  const [topicError, setTopicError] = useState<string | null>(null);

  const feedsQuery = useQuery({
    queryKey: queryKeys.feeds(selectedTopicId),
    queryFn: () => listFeeds(selectedTopicId ?? undefined),
  });

  const createTopicMutation = useMutation({
    mutationFn: createTopic,
    onSuccess: (topic) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.topics });
      setSelectedTopicId(topic.id);
      setNewTopicName("");
      setTopicError(null);
    },
  });
  const deleteTopicMutation = useMutation({
    mutationFn: deleteTopic,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.topics });
      queryClient.invalidateQueries({ queryKey: queryKeys.feeds(selectedTopicId) });
      setSelectedTopicId(null);
    },
  });
  const createFeedMutation = useMutation({
    mutationFn: createFeed,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.feeds(selectedTopicId) });
    },
  });
  const deleteFeedMutation = useMutation({
    mutationFn: deleteFeed,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.feeds(selectedTopicId) });
    },
  });

  const topicOptions = topicsQuery.data ?? [];

  const selectedTopicName =
    topicOptions.find((item) => item.id === selectedTopicId)?.name ?? null;

  async function handleCreateTopic(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setTopicError(null);
    const name = newTopicName.trim();
    if (!name) {
      setTopicError("Topic name is required.");
      return;
    }
    try {
      await createTopicMutation.mutateAsync({ name });
    } catch (error) {
      setTopicError(error instanceof Error ? error.message : "Failed to create topic.");
    }
  }

  return (
    <section>
      <h2>Settings</h2>
      <div className="settings-grid">
        <article className="panel">
          <h3>Topics</h3>
          <form className="topic-form" onSubmit={handleCreateTopic}>
            <input
              type="text"
              placeholder="AI"
              value={newTopicName}
              onChange={(event) => setNewTopicName(event.target.value)}
            />
            <button type="submit" disabled={createTopicMutation.isPending}>
              {createTopicMutation.isPending ? "Creating..." : "Create topic"}
            </button>
          </form>
          {topicError ? <p className="error">{topicError}</p> : null}
          <ul className="list">
            {topicOptions.map((topic) => (
              <li key={topic.id}>
                <button
                  type="button"
                  className={selectedTopicId === topic.id ? "link active" : "link"}
                  onClick={() => setSelectedTopicId(topic.id)}
                >
                  {topic.name}
                </button>
                <button
                  type="button"
                  className="danger"
                  onClick={() => deleteTopicMutation.mutate(topic.id)}
                  disabled={deleteTopicMutation.isPending}
                >
                  Delete
                </button>
              </li>
            ))}
          </ul>
        </article>

        <article className="panel">
          <h3>Feeds</h3>
          <p className="meta">
            {selectedTopicName ? `Selected topic: ${selectedTopicName}` : "All feeds"}
          </p>
          <FeedForm
            disabled={selectedTopicId === null || createFeedMutation.isPending}
            onSubmit={async ({ url, title }) => {
              if (selectedTopicId === null) {
                throw new Error("Select a topic before adding a feed.");
              }
              await createFeedMutation.mutateAsync({
                topic_id: selectedTopicId,
                url,
                title,
              });
            }}
          />
          {feedsQuery.isLoading ? <p>Loading feeds...</p> : null}
          {feedsQuery.isError ? (
            <p className="error">
              {feedsQuery.error instanceof Error
                ? feedsQuery.error.message
                : "Failed to load feeds."}
            </p>
          ) : null}
          <ul className="list">
            {(feedsQuery.data ?? []).map((feed) => (
              <li key={feed.id}>
                <span>{feed.title ?? feed.url}</span>
                <button
                  type="button"
                  className="danger"
                  onClick={() => deleteFeedMutation.mutate(feed.id)}
                >
                  Delete
                </button>
              </li>
            ))}
          </ul>
        </article>
      </div>
    </section>
  );
}
