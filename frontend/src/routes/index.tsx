import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { DigestCard } from "../components/DigestCard";
import { FilterBar } from "../components/FilterBar";
import { generateDigest, getLatestDigest, listTopics } from "../api/client";
import { queryKeys } from "../queryKeys";

export function DashboardPage() {
  const queryClient = useQueryClient();
  const digestQuery = useQuery({
    queryKey: queryKeys.digestLatest,
    queryFn: getLatestDigest,
    staleTime: 1000 * 60 * 5,
  });
  const topicsQuery = useQuery({
    queryKey: queryKeys.topics,
    queryFn: listTopics,
    staleTime: 1000 * 60 * 5,
  });
  const generateMutation = useMutation({
    mutationFn: generateDigest,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.digestLatest });
    },
  });

  const [selectedTopicId, setSelectedTopicId] = useState<number | null>(null);

  if (digestQuery.isLoading) {
    return <p>Loading latest digest...</p>;
  }

  if (digestQuery.isError) {
    const message =
      digestQuery.error instanceof Error
        ? digestQuery.error.message
        : "Failed to load digest.";
    return (
      <section>
        <h2>Latest digest</h2>
        <p className="error">{message}</p>
      </section>
    );
  }

  const digest = digestQuery.data;

  return (
    <section>
      <div className="section-header">
        <h2>Latest digest</h2>
        <button
          type="button"
          onClick={() => generateMutation.mutate()}
          disabled={generateMutation.isPending}
        >
          {generateMutation.isPending ? "Generating..." : "Generate digest"}
        </button>
      </div>
      {generateMutation.isError ? (
        <p className="error">
          {generateMutation.error instanceof Error
            ? generateMutation.error.message
            : "Failed to generate digest."}
        </p>
      ) : null}

      <FilterBar
        topics={topicsQuery.data ?? []}
        selectedTopicId={selectedTopicId}
        onSelectTopic={setSelectedTopicId}
      />

      {digest?.items?.length ? (
        <div className="digest-grid">
          {digest.items
            .filter((item) =>
              selectedTopicId === null ? true : item.topic_id === selectedTopicId,
            )
            .map((item) => (
              <DigestCard key={item.id} item={item} />
            ))}
        </div>
      ) : (
        <p>No digest available yet. Generate one to populate this dashboard.</p>
      )}
    </section>
  );
}
