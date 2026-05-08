import type { Topic } from "../types";
import { TopicChip } from "./TopicChip";

type FilterBarProps = {
  topics: Topic[];
  selectedTopicId: number | null;
  onSelectTopic: (topicId: number | null) => void;
};

export function FilterBar({
  topics,
  selectedTopicId,
  onSelectTopic,
}: FilterBarProps) {
  return (
    <div className="filter-bar">
      <button
        type="button"
        className={selectedTopicId === null ? "topic-chip selected" : "topic-chip"}
        onClick={() => onSelectTopic(null)}
      >
        All topics
      </button>
      {topics.map((topic) => (
        <TopicChip
          key={topic.id}
          topic={topic}
          selected={selectedTopicId === topic.id}
          onClick={(topicId) => onSelectTopic(topicId)}
        />
      ))}
    </div>
  );
}
