import type { DigestItem } from "../types";

type DigestCardProps = {
  item: DigestItem;
};

export function DigestCard({ item }: DigestCardProps) {
  return (
    <article className="digest-card">
      <h3>{item.headline}</h3>
      <ul>
        {item.bullets.map((bullet, index) => (
          <li key={`${item.id}-${index}`}>{bullet}</li>
        ))}
      </ul>
      <p className="meta">Cluster size: {item.cluster_size}</p>
    </article>
  );
}
