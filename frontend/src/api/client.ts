import type {
  CreateFeedInput,
  CreateTopicInput,
  Digest,
  Feed,
  GenerateDigestResponse,
  Topic,
} from "../types";

type ApiError = {
  detail?: string;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    try {
      const errorBody = (await response.json()) as ApiError;
      if (errorBody.detail) {
        detail = errorBody.detail;
      }
    } catch {
      // Keep fallback detail if error body is not JSON.
    }
    throw new Error(detail);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export function getLatestDigest(): Promise<Digest> {
  return request<Digest>("/api/digest/latest");
}

export function generateDigest(): Promise<GenerateDigestResponse> {
  return request<GenerateDigestResponse>("/api/digest/generate", {
    method: "POST",
  });
}

export function listTopics(): Promise<Topic[]> {
  return request<Topic[]>("/api/topics");
}

export function createTopic(payload: CreateTopicInput): Promise<Topic> {
  return request<Topic>("/api/topics", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deleteTopic(topicId: number): Promise<void> {
  return request<void>(`/api/topics/${topicId}`, {
    method: "DELETE",
  });
}

export function listFeeds(topicId?: number): Promise<Feed[]> {
  const query = topicId ? `?topic_id=${topicId}` : "";
  return request<Feed[]>(`/api/feeds${query}`);
}

export function createFeed(payload: CreateFeedInput): Promise<Feed> {
  return request<Feed>("/api/feeds", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deleteFeed(feedId: number): Promise<void> {
  return request<void>(`/api/feeds/${feedId}`, {
    method: "DELETE",
  });
}
