import { useCallback, useEffect, useRef, useState } from "react";

/** Load something from the API with the three states every screen needs: loading, error (with retry), data.
 *  `load` is re-run when `deps` change or `reload()` is called. A slow earlier request never overwrites a newer one. */
export function useLoad(load, deps = []) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const ticket = useRef(0);
  const run = useCallback((keepData = false) => {
    const t = ++ticket.current;
    setState((s) => ({ data: keepData ? s.data : null, error: null, loading: true }));
    return Promise.resolve()
      .then(load)
      .then((data) => { if (t === ticket.current) setState({ data, error: null, loading: false }); return data; })
      .catch((e) => { if (t === ticket.current) setState((s) => ({ data: keepData ? s.data : null, error: e, loading: false })); });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(() => { run(); return () => { ticket.current += 1; }; }, [run]);
  const setData = useCallback((fn) => setState((s) => ({ ...s, data: typeof fn === "function" ? fn(s.data) : fn })), []);
  return { ...state, reload: run, setData };
}
