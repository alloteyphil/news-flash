import type { Topic } from "../types";

type TopicChipProps = {
  topic: Topic;
  selected: boolean;
  onClick: (topicId: number) => void;
};

export function TopicChip({ topic, selected, onClick }: TopicChipProps) {
  return (
    <button
      type="button"
      className={selected ? "topic-chip selected" : "topic-chip"}
      onClick={() => onClick(topic.id)}
    >
      {topic.name}
    </button>
  );
}
