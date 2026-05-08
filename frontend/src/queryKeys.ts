export const queryKeys = {
  digestLatest: ["digest", "latest"] as const,
  topics: ["topics"] as const,
  feeds: (topicId: number | null) => ["feeds", topicId] as const,
};
