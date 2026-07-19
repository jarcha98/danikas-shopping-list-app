import { Link } from "react-router-dom";
import { APP_VERSION } from "../version";

function Footer({ isAuthenticated }) {
  const year = new Date().getFullYear();

  return (
    <footer className="site-footer">
      <div className="site-footer__inner">
        <nav className="site-footer__nav" aria-label="Footer">
          {isAuthenticated ? (
            <>
              <Link to="/list" className="site-footer__link">
                My List
              </Link>
              <Link to="/dashboard" className="site-footer__link">
                Overview
              </Link>
            </>
          ) : (
            <>
              <Link to="/login" className="site-footer__link">
                Log in
              </Link>
              <Link to="/signup" className="site-footer__link">
                Sign up
              </Link>
            </>
          )}
        </nav>
        <p className="site-footer__copy">
          © {year} Wishlist <span className="site-footer__version">v{APP_VERSION}</span>
        </p>
        <p className="site-footer__tagline">Save what you love</p>
      </div>
    </footer>
  );
}

export default Footer;
