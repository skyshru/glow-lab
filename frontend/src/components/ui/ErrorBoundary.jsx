import { Component } from "react";
import { Link } from "react-router-dom";
import Button from "./Button.jsx";
import { ErrorState } from "./States.jsx";

/** Catches a crash in one screen so the whole app does not go blank. Give it a new `key` per route to reset it. */
export default class ErrorBoundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch(error) { console.error("Screen crashed:", error); } // eslint-disable-line no-console
  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <ErrorState
        title="This screen hit a problem"
        message="Nothing you saved was lost. Reload the page, or go back to the start."
        onRetry={() => window.location.reload()}
        retryLabel="Reload the page"
        action={<Button as={Link} to="/" variant="secondary" onClick={() => this.setState({ failed: false })}>Go to Home</Button>}
      />
    );
  }
}
