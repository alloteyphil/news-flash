export type DigestItem = {
  id: number;
  topic_id: number | null;
  headline: string;
  bullets: string[];
  cluster_size: number;
};

export type Digest = {
  id: number;
  generated_at: string;
  article_count: number;
  items: DigestItem[];
};

export type GenerateDigestResponse = {
  digest: Digest | null;
  articles_considered: number;
  clusters_total: number;
  clusters_summarised: number;
  summariser_mode: string;
};

export type Topic = {
  id: number;
  name: string;
  created_at: string;
};

export type Feed = {
  id: number;
  topic_id: number;
  url: string;
  title: string | null;
  created_at: string;
  last_fetched_at: string | null;
};

export type CreateTopicInput = {
  name: string;
};

export type CreateFeedInput = {
  topic_id: number;
  url: string;
  title?: string;
};
