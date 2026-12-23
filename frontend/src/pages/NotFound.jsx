import { Link } from "react-router-dom";
import { Button, EmptyState } from "../components/ui";

export default function NotFound() {
  return (
    <div className="pt-8">
      <h1 className="sr-only">Page not found</h1>
      <EmptyState
        title="We couldn't find that page"
        action={<Button as={Link} to="/">Go to Home</Button>}
      >
        The link may be old or mistyped. Pick a role from the top bar to carry on.
      </EmptyState>
    </div>
  );
}
