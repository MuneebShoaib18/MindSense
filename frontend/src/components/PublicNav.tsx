import { Link } from "react-router-dom";

export default function PublicNav({ prompt, to, action }: { prompt: string; to: string; action: string }) {
  return (
    <nav className="nav">
      <Link to="/" className="logo">
        <i />
        MindSense
      </Link>
      <div className="user">
        <span className="muted">{prompt}</span>
        <Link className="btn" to={to}>
          {action}
        </Link>
      </div>
    </nav>
  );
}
