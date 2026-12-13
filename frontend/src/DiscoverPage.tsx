import { useEffect, useState } from "react";

type Project = {
  id: number;
  full_name: string;
  description: string;
  language: string | null;
  stars: number;
  forks: number;
  license: string | null;
  updated_at: string;
  topics: string[];
};

type Blog = {
  id: number;
  title: string;
  description: string;
  author: string;
  path: string;
  published_at: string;
  reading_time_minutes: number;
  tags: string[];
};

type Catalog = { projects: Project[]; blogs: Blog[]; updated_at: string; stale: boolean };
const languages = [["all", "All languages"], ["python", "Python"], ["typescript", "TypeScript"], ["javascript", "JavaScript"], ["go", "Go"], ["rust", "Rust"]];
const topics = [["all", "All topics"], ["webdev", "Web development"], ["python", "Python"], ["devops", "DevOps"], ["ai", "AI"], ["beginners", "For beginners"]];
const engineeringBlogs = [
  { name: "Cloudflare Blog", summary: "Networking, security, and reliability at internet scale.", href: "https://blog.cloudflare.com/" },
  { name: "GitHub Engineering", summary: "Developer workflows, architecture, and platform engineering.", href: "https://github.blog/engineering/" },
  { name: "Netflix TechBlog", summary: "Engineering decisions behind streaming and large-scale systems.", href: "https://netflixtechblog.com/" },
];
const date =  new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });
const count = new Intl.NumberFormat();

export function ExploreNav({ active }: { active: "topics" | "projects" | "blogs" }) {
  return <nav className="explore-nav" aria-label="Explore sections">
    <a aria-current={active === "topics" ? "page" : undefined} href="/technologies">Technologies</a>
    <a aria-current={active === "projects" ? "page" : undefined} href="/explore/projects">GitHub projects</a>
    <a aria-current={active === "blogs" ? "page" : undefined} href="/explore/blogs">Tech blogs</a>
  </nav>;
}

export function DiscoverPage({ kind }: { kind: "projects" | "blogs" }) {
  const isProjects = kind === "projects";
  const options = isProjects ? languages : topics;
  const key = isProjects ? "language" : "topic";
  const route = "/explore/" + kind;
  const params = new URLSearchParams(window.location.search);
  const requested = params.get(key);
  const selection = options.find(([value]) => value === requested)?.[0] ?? "all";
  const selected = params.get("item");
  const [state, setState] = useState<Catalog | "failed" | "missing" | null>(null);
  const [attempt, setAttempt] = useState(0);

  function url(filter: string, id?: number) {
    const query = new URLSearchParams();
    if (filter !== "all") query.set(key, filter);
    if (id !== undefined) query.set("item", String(id));
    return route + (query.size ? "?" + query : "");
  }

  useEffect(() => {
    document.title = (isProjects ? "GitHub projects" : "Tech blogs") + " | ReadX";
    const controller = new AbortController();
    setState(null);
    const endpoint = "/api/discover/" + kind + (selected ? "/" + encodeURIComponent(selected) : "?" + key + "=" + selection);
    fetch(endpoint, { signal: controller.signal })
      .then(async (response) => {
        if (selected && response.status === 404) {
          setState("missing");
          return;
        }
        if (!response.ok) throw new Error("Could not load discovery");
        const result = await response.json();
        setState(selected ? {
          projects: isProjects ? [result as Project] : [],
          blogs: isProjects ? [] : [result as Blog],
          updated_at: "",
          stale: false,
        } : result as Catalog);
      })
      .catch(() => { if (!controller.signal.aborted) setState("failed"); });
    return () => controller.abort();
  }, [kind, key, selection, isProjects, attempt, selected]);

  const project = state && typeof state !== "string" ? state.projects.find((item) => String(item.id) === selected) : undefined;
  const blog = state && typeof state !== "string" ? state.blogs.find((item) => String(item.id) === selected) : undefined;

  return <main id="main-content" className="discovery-page discovery-edition">
    <ExploreNav active={kind} />
    {selected ? <a className="discovery-back" href={url(selection)}>← Back to {isProjects ? "projects" : "blogs"}</a> : (
      <>
        <div className="page-banner">
          <h1>{isProjects ? "GitHub projects" : "Tech blogs"}</h1>
          <p>{isProjects ? "Browse public repositories ranked by total GitHub stars." : "Discover popular developer posts from the past 30 days on DEV Community."}</p>
        </div>
        {!isProjects && <section className="catalog-section" aria-labelledby="engineering-blogs">
          <h2 id="engineering-blogs">Engineering blogs to follow</h2>
          <ul className="blog-sources">
            {engineeringBlogs.map((entry) => <li key={entry.href}>
              <a href={entry.href}>{entry.name}</a>
              <p>{entry.summary}</p>
            </li>)}
          </ul>
        </section>}
        <div className="discovery-toolbar">
          <label>{isProjects ? "Programming language" : "Topic"}
            <select value={selection} onChange={(event) => window.location.assign(url(event.target.value))}>
              {options.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </label>
        </div>
      </>
    )}
    {state === null ? <p role="status">Loading {kind}…</p> : state === "missing" ? <p>This item could not be found.</p> : state === "failed" ? (
      <div className="discovery-status">
        <p role="alert">Could not load {kind} right now.</p>
        <button className="ui-button" type="button" onClick={() => setAttempt(attempt + 1)}>Try again</button>
      </div>
    ) : <>
      {state.stale && <p role="status" className="discovery-status">Showing results saved on {date.format(new Date(state.updated_at))}.</p>}
      {selected ? (
        project ? <ProjectDetail project={project} /> : blog ? <BlogDetail blog={blog} /> : (
          <p>This item is no longer in the current selection.</p>
        )
      ) : (
        <>
          {isProjects ? <p className="catalog-label">Most starred · Updated {date.format(new Date(state.updated_at))}</p> : null}
          {state.projects.length === 0 && state.blogs.length === 0 ? <p>No results for this selection.</p> : (
            <ul className="discovery-list">
              {state.projects.map((item) => <li key={item.id}>
                <div className="discovery-meta"><span>{item.language ?? "Repository"}</span><span>{count.format(item.stars)} stars</span></div>
                <h2><a href={url(selection, item.id)}>{item.full_name}</a></h2>
                <p>{item.description}</p>
              </li>)}
              {state.blogs.map((item) => <li key={item.id}>
                <div className="discovery-meta"><span>{item.author}</span><span>{item.reading_time_minutes} min read</span></div>
                <h2><a href={url(selection, item.id)}>{item.title}</a></h2>
                <p>{item.description}</p>
              </li>)}
            </ul>
          )}
        </>
      )}
    </>}
  </main>;
}

function ProjectDetail({ project }: { project: Project }) {
  const source = "https://github.com/" + project.full_name.split("/").map(encodeURIComponent).join("/");
  return <article className="discovery-detail">
    <h1>{project.full_name}</h1>
    <p className="discovery-lead">{project.description}</p>
    <dl className="discovery-facts">
      <div><dt>Stars</dt><dd>{count.format(project.stars)}</dd></div>
      <div><dt>Forks</dt><dd>{count.format(project.forks)}</dd></div>
      <div><dt>Language</dt><dd>{project.language ?? "Unspecified"}</dd></div>
      <div><dt>License</dt><dd>{project.license && project.license !== "NOASSERTION" ? project.license : "Check the repository"}</dd></div>
      <div><dt>Last code update</dt><dd>{date.format(new Date(project.updated_at))}</dd></div>
    </dl>
    <TopicLinks topics={project.topics} />
    <footer className="discovery-source">
      <h2>Source and getting started</h2>
      <a href={source}>Repository and README on GitHub</a>
      <a href={source + "/releases"}>Release notes</a>
    </footer>
  </article>;
}

function BlogDetail({ blog }: { blog: Blog }) {
  return <article className="discovery-detail">
    <p className="discovery-meta">{blog.author} · {date.format(new Date(blog.published_at))} · {blog.reading_time_minutes} min read</p>
    <h1>{blog.title}</h1>
    <h2>About this post</h2>
    <p className="discovery-lead">{blog.description}</p>
    <TopicLinks topics={blog.tags} />
    <footer className="discovery-source">
      <h2>Source</h2>
      <a href={"https://dev.to" + blog.path}>Read the post on DEV Community</a>
    </footer>
  </article>;
}

function TopicLinks({ topics }: { topics: string[] }) {
  if (!topics.length) return null;
  return <ul aria-label="Topics" className="story-tags">
    {topics.map((topic) => <li key={topic}><a className="story-tag" href={"/news?q=" + encodeURIComponent(topic)}>{topic}</a></li>)}
  </ul>;
}
