import { Link } from "react-router-dom";

// MindSense mark: a simple sprout in a circle (growth, calm). Original artwork.
export default function Logo() {
  return (
    <Link to="/" className="logo" aria-label="MindSense home">
      <span className="mark" aria-hidden>
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="1.8" strokeLinecap="round">
          <path d="M12 21v-8" />
          <path d="M12 13c0-4 3-7 7-7 0 4-3 7-7 7z" fill="rgba(255,255,255,.25)" />
          <path d="M12 15c0-3.3-2.5-6-6-6 0 3.3 2.5 6 6 6z" fill="rgba(255,255,255,.25)" />
        </svg>
      </span>
      <span>
        <span className="name">MindSense</span>
        <span className="tag">Preliminary screening</span>
      </span>
    </Link>
  );
}
