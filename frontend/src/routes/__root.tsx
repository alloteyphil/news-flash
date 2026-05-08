import { Link, Outlet } from "@tanstack/react-router";

export function RootLayout() {
  return (
    <div className="app-shell">
      <header className="topbar">
        <h1>News Flash</h1>
        <nav className="topnav">
          <Link to="/" activeProps={{ className: "active" }}>
            Digest
          </Link>
          <Link to="/settings" activeProps={{ className: "active" }}>
            Settings
          </Link>
        </nav>
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
