import { Link } from "react-router-dom";
import Logo from "./Logo";
import TopStrip from "./TopStrip";

export default function PublicNav({ prompt, to, action }: { prompt: string; to: string; action: string }) {
  return (
    <>
      <TopStrip />
      <nav className="nav">
        <div className="in">
          <Logo />
          <div className="user">
            <span className="muted">{prompt}</span>
            <Link className="btn p" to={to}>
              {action}
            </Link>
          </div>
        </div>
      </nav>
    </>
  );
}
