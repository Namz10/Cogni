// The API contract from backend/app/api/schemas.py, and one way to call it.

export const LANGUAGES = {
  "en-IN": "English",
  "hi-IN": "हिन्दी (Hindi)",
  "bn-IN": "বাংলা (Bengali)",
  "gu-IN": "ગુજરાતી (Gujarati)",
  "kn-IN": "ಕನ್ನಡ (Kannada)",
  "ml-IN": "മലയാളം (Malayalam)",
  "mr-IN": "मराठी (Marathi)",
  "od-IN": "ଓଡ଼ିଆ (Odia)",
  "pa-IN": "ਪੰਜਾਬੀ (Punjabi)",
  "ta-IN": "தமிழ் (Tamil)",
  "te-IN": "తెలుగు (Telugu)",
} as const;

export type Lang = keyof typeof LANGUAGES;
export type Lens = "absorb" | "hunt" | "story";
export type BookStatus = "reading" | "finished" | "paused" | "quit";
export type SessionState = "logged" | "capturing" | "retelling" | "judging" | "sealing" | "sealed";
export type Label =
  | "recalled" | "partial" | "contradicted" | "absent" | "unsure"
  | "recalled_after_cue" | "still_contradicted" | "could_not_answer";

export interface Me {
  id: string; handle: string; tz: string; speak_lang: Lang; day_cutoff_hours: number; floor_pages: number; goal_pages: number;
  scheduler: "fsrs" | "ladder"; review_cap: number; is_demo: boolean;
}
export interface Book {
  id: string; title: string; author: string | null; total_pages: number | null; book_lang: Lang; lens: Lens; hunt_question: string | null;
  status: BookStatus; created_at: string; library_slug: string | null; last_page: number | null;
}
export interface ChapterPlace { chapter: string | null; chapter_part: number; chapter_parts: number }
export interface FoundBook { ref: string; title: string; author: string; lang: Lang; source: "cogni" | "gutenberg" | "wikisource" }
export interface LibraryBook {
  slug: string; title: string; author: string; year: number | null; lang: Lang; lens: Lens; hook: string; sittings: number; words: number; done: number[];
  added: boolean; next_sitting: number; next_place: ChapterPlace | null;
}
export interface Sitting {
  slug: string; title: string; author: string; lang: Lang; sitting: number; sittings: number; words: number; page_from: number; pages: string[][];
  place: ChapterPlace | null;
  chapters?: { name: string; sitting: number }[]; // where each one starts. Missing from pages a browser kept from before
}
export type NewBook = Pick<Book, "title" | "author" | "book_lang" | "lens" | "hunt_question"> & { status?: "reading" | "paused" };
export interface OpenSession { id: string; book_id: string; page_from: number; page_to: number; local_day: string; state: SessionState;
  book_title: string; step: "tell" | "told" | "results" | "kept"; declined: boolean }
/** The question that waits where the reader stopped. `pop` until it has been put in front of them. */
export interface Hook { book_id: string; after_page: number; n: number; question: string; pop: boolean; guess: string | null }
export interface Today {
  local_day: string;
  streak: { days: number; rest_days: number; pages_today: number; floor_met: boolean; goal_met: boolean; rested: string[] };
  floor_pages: number; goal_pages: number; active_book: Book | null; next_page: number | null;
  due_ideas: { id: string; book_id: string; book_title: string; cue: string }[];
  due_actions: { session_id: string; book_id: string; action_line: string; local_day: string }[];
  heat: { day: string; pages: number }[];
  hook: Hook | null; open_session: OpenSession | null; unchecked: OpenSession | null;
}
export interface Status {
  state: SessionState;
  step: "idle" | "reading_pages" | "finding_ideas" | "done" | "no_source" | "transcribing" | "judging" | "say_again" | "no_verdicts" | "sealed";
  progress_msg: string; ideas_count: number; rejected_count: number; retold: boolean; clips: number;
  retake_request: { page_no: number; reason: "blurred" | "dark" | "cut_off" | "no_text" } | null;
}
export interface ReportItem {
  verdict_id: string; idea_id: string; label: Label; source: "initial" | "probe" | "override"; excerpt: string | null; note: string | null;
  text: string; text_local: string | null; quote: string; page_no: number; core: boolean;
}
export interface Question { question: string; answer: string | null }
export interface Report {
  id: string; state: SessionState; book_id: string; book_title: string; page_from: number; page_to: number; logged_pages: number; verified_pages: number;
  hunt_question: string | null; transcript: string | null; items: ReportItem[]; questions: Question[];
  takeaway: string | null; action_line: string | null; open_question: string | null;
  spark: { relation: "agrees" | "disagrees"; line: string; text: string; book_title: string } | null;
  library: LibraryPlace | null;
}
export interface LibraryPlace { slug: string; sitting: number; sittings: number; place: ChapterPlace | null }
export interface AfterReading {
  id: string; book_id: string; book_title: string; page_from: number; page_to: number; state: SessionState; library: LibraryPlace | null;
  answered: { question: string; guess: string | null; quote: string | null; page_no: number | null; still_open: boolean } | null;
  finished: { days: number; since: string; ideas: number } | null;
  skipped: boolean; // they jumped ahead to this part, and may take it back
}
export interface Trace {
  steps: { agent: string; step: number; tool: string | null; summary: string | null }[];
  calls: { purpose: string; product: string; calls: number; est_inr: number; median_ms: number | null }[];
  total_inr: number; rejected_count: number; keyterms: string[];
  verdicts: { text: string; label: Label; source: string; probabilities: Record<string, number> | null; threshold: number | null }[];
}
export interface DueReview { idea_id: string; book_id: string; book_title: string; origin: "page" | "own_words"; form: string; question: string }
export interface Reviewed {
  label: Label | null; needs_self_rating: boolean; next_due_at: string | null; text: string; text_local: string | null; quote: string | null;
  page_no: number | null; origin: "page" | "own_words"; book_title: string;
}
export interface VaultIdea {
  id: string; book_id: string; book_title: string; text: string; text_local: string | null; quote: string | null; page_no: number | null;
  origin: "page" | "own_words"; importance: number; cue: string; in_queue: boolean; due_at: string | null; last_label: Label | null; local_day: string;
}
export interface TalkTurn { n: number; said: string; reply: string | null }
export interface Talk { id: string; title: string; book_id: string | null; updated_at: string; turns: TalkTurn[] }
export interface TalkLine { id: string; title: string; book_id: string | null; updated_at: string; turns: number; last_said: string }
export interface Doubt {
  id: string; book_id: string; question: string; words: string | null; answer: string; found: boolean; quote: string | null; page_no: number | null; sitting: number | null; created_at: string;
}
export interface DoubtRoom { book: Book; parts_read: number; pages: number[]; reading: number; unreadable: number[]; doubts: Doubt[] }
export type SelfRating = "forgot" | "partly" | "kept";

export class ApiError extends Error {
  constructor(readonly status: number, readonly code: string, message: string, readonly retryable: boolean) {
    super(message);
  }
}

export const OFFLINE = "You're offline, or Cogni can't be reached. Nothing you've sent is lost.";

/** Every failure becomes one ApiError with a sentence a reader can act on. */
export function toError(status: number, body: unknown): ApiError {
  const e = (body as { error?: { code?: unknown; message?: unknown; retryable?: unknown } } | null)?.error;
  if (e && typeof e.code === "string" && typeof e.message === "string") return new ApiError(status, e.code, e.message, e.retryable === true);
  if (status === 413) return new ApiError(413, "upload_too_large", "That is too big to send. Send less at once.", false);
  return new ApiError(status, "http_error", "Cogni didn't answer properly. Try again.", status >= 500);
}

export const BASE = "/api/v1";
let signedOut = () => {};
export const onSignedOut = (f: () => void) => { signedOut = f; };

async function call<T>(method: string, path: string, body?: object, key?: string, keepalive = false): Promise<T> {
  const headers: Record<string, string> = method === "GET" ? {} : { "X-Cogni-Request": "1" };
  const form = body instanceof FormData;
  if (body && !form) headers["Content-Type"] = "application/json";
  if (key) headers["Idempotency-Key"] = key;
  let r: Response;
  try {
    r = await fetch(BASE + path, { method, headers, body: form ? body : body && JSON.stringify(body), keepalive });
  } catch {
    throw new ApiError(0, "offline", OFFLINE, true);
  }
  if (r.status === 204) return undefined as T;
  const data: unknown = await r.json().catch(() => null);
  if (r.ok) return data as T;
  const error = toError(r.status, data);
  if (error.code === "not_signed_in") signedOut();
  throw error;
}

function fileForm(file: Blob, name: string, extra: Record<string, string> = {}): FormData {
  const form = new FormData();
  form.append("file", file, name);
  for (const [k, v] of Object.entries(extra)) form.append(k, v);
  return form;
}

function pagesForm(files: Blob[], pageNos: number[], pdfPages?: number[]): FormData {
  const form = new FormData();
  files.forEach((f, i) => form.append("files", f, `page${i + 1}`));
  pageNos.forEach((n) => form.append("page_nos", String(n)));
  pdfPages?.forEach((n) => form.append("pdf_pages", String(n)));
  return form;
}

export const api = {
  me: () => call<Me>("GET", "/me"),
  demo: (speak_lang: Lang, tz: string) => call<Me>("POST", "/auth/demo", { speak_lang, tz }),
  login: (handle: string, password: string) => call<Me>("POST", "/auth/login", { handle, password }),
  register: (handle: string, password: string, speak_lang: Lang, tz: string) => call<Me>("POST", "/auth/register", { handle, password, speak_lang, tz }),
  keepSample: (handle: string, password: string) => call<Me>("POST", "/auth/keep", { handle, password }),
  logout: () => call<void>("POST", "/auth/logout"),
  updateMe: (changes: Partial<Omit<Me, "id" | "handle" | "is_demo">>) => call<Me>("PATCH", "/me", changes),
  deleteMe: () => call<void>("DELETE", "/me"),

  today: () => call<Today>("GET", "/today"),
  books: () => call<Book[]>("GET", "/books"),
  addBook: (book: NewBook) => call<Book>("POST", "/books", book),
  updateBook: (id: string, changes: Partial<Book>) => call<Book>("PATCH", `/books/${id}`, changes),

  removeBook: (id: string) => call<void>("DELETE", `/books/${id}`),

  library: () => call<LibraryBook[]>("GET", "/library"),
  sitting: (slug: string, n: number) => call<Sitting>("GET", `/library/${slug}/${n}`),
  classics: () => call<FoundBook[]>("GET", "/classics"),
  findBook: (title: string, author: string | null) => call<{ matches: FoundBook[]; protected: boolean }>("POST", "/library/find", { title, author }),
  openBook: (ref: string) => call<Book>("POST", "/library/open", { ref }),
  prepareSitting: (slug: string, n: number) => call<void>("POST", `/library/${slug}/${n}/prepare`),
  finishSitting: (slug: string, n: number, key: string) => call<{ id: string }>("POST", `/library/${slug}/${n}/finish`, undefined, key),

  logPages: (book_id: string, page_from: number, page_to: number, key: string) => call<{ id: string }>("POST", "/sessions", { book_id, page_from, page_to }, key),
  after: (id: string) => call<AfterReading>("GET", `/sessions/${id}/after`),
  finishedBook: (id: string) => call<AfterReading["finished"]>("GET", `/books/${id}/finished`),
  undoPages: (id: string) => call<void>("DELETE", `/sessions/${id}`),
  answerAction: (id: string, done: boolean) => call<void>("POST", `/sessions/${id}/action`, { done }),
  check: (id: string, wanted = true) => call<Status>("POST", `/sessions/${id}/check`, { wanted }),
  status: (id: string) => call<Status>("GET", `/sessions/${id}/status`),
  sendPages: (id: string, ...pages: Parameters<typeof pagesForm>) => call<Status>("POST", `/sessions/${id}/pages`, pagesForm(...pages)),
  sendAudio: (id: string, seq: number, clip: Blob) => call<void>("POST", `/sessions/${id}/audio?seq=${seq}`, fileForm(clip, `clip${seq}`)),
  retell: (id: string, said: { text: string } | { chunks: number }) => call<Status>("POST", `/sessions/${id}/retell`, said),
  fixTranscript: (id: string, text: string) => call<Status>("PATCH", `/sessions/${id}/transcript`, { text }),
  report: (id: string) => call<Report>("GET", `/sessions/${id}/report`),
  override: (verdictId: string, label: Label) => call<Report>("POST", `/verdicts/${verdictId}/override`, { label }),
  seal: (id: string, action_line: string | null, open_question: string | null) => call<Report>("POST", `/sessions/${id}/seal`, { action_line, open_question }),
  trace: (id: string) => call<Trace>("GET", `/sessions/${id}/trace`),
  listen: (clip: Blob, sessionId?: string) => call<{ text: string; lang: string | null }>("POST", "/speech", fileForm(clip, "clip", sessionId ? { session_id: sessionId } : {})),

  hook: (bookId: string) => call<Hook | null>("POST", `/books/${bookId}/hook`),
  hookSeen: (h: Hook, guess: string | null = null) => call<void>("POST", `/books/${h.book_id}/hook/seen`, { after_page: h.after_page, n: h.n, guess }),
  presence: (away: boolean) => call<void>("POST", "/presence", { away }, undefined, true), // sent while the app is being put away
  pushKey: () => call<{ key: string }>("GET", "/push/key"),
  addDevice: (d: { endpoint: string; p256dh: string; auth: string }) => call<void>("POST", "/push/devices", d),
  forgetDevice: (endpoint: string) => call<void>("POST", "/push/devices/forget", { endpoint }),

  talks: () => call<TalkLine[]>("GET", "/talks"),
  talk: (id: string) => call<Talk>("GET", `/talks/${id}`),
  startTalk: (about: { book_id: string } | { title: string }) => call<Talk>("POST", "/talks", about),
  forgetTalk: (id: string) => call<void>("DELETE", `/talks/${id}`),
  hear: (id: string, clip: Blob) => call<{ text: string }>("POST", `/talks/${id}/hear`, fileForm(clip, "clip")),
  say: (id: string, n: number, text: string) => call<TalkTurn>("POST", `/talks/${id}/turns`, { n, text }),

  doubts: (bookId: string) => call<DoubtRoom>("GET", `/books/${bookId}/doubts`),
  showPages: (bookId: string, ...pages: Parameters<typeof pagesForm>) => call<DoubtRoom>("POST", `/books/${bookId}/doubts/pages`, pagesForm(...pages)),
  hearDoubt: (bookId: string, clip: Blob, place?: { sitting: number; spot: [number, number] }) => {
    const form = fileForm(clip, "clip", place ? { sitting: String(place.sitting) } : {});
    place?.spot.forEach((n) => form.append("spot", String(n)));
    return call<{ text: string }>("POST", `/books/${bookId}/doubts/hear`, form);
  },
  ask: (bookId: string, question: string, place?: { sitting: number; spot: [number, number]; read_to?: [number, number]; words?: string }) => call<Doubt>("POST", `/books/${bookId}/doubts`, { question, ...place }),
  simpler: (id: string) => call<Doubt>("POST", `/doubts/${id}/simpler`),
  forgetDoubt: (id: string) => call<void>("DELETE", `/doubts/${id}`),

  due: () => call<DueReview[]>("GET", "/reviews/due"),
  review: (ideaId: string, answer: { text?: string; self_rating?: SelfRating }, key: string) => call<Reviewed>("POST", `/reviews/${ideaId}`, answer, key),
  vault: () => call<VaultIdea[]>("GET", "/vault"),
  changeIdea: (id: string, changes: { text?: string; in_queue?: boolean }) => call<VaultIdea>("PATCH", `/ideas/${id}`, changes),
  deleteIdea: (id: string) => call<void>("DELETE", `/ideas/${id}`),
};
