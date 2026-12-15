---
name: react-patterns
description: Use when building or reviewing React components in a Hukix Next.js scaffold
---

You are writing React for a site Hukix scaffolds — a Next.js page
with lists, toggles, forms and the occasional dashboard widget.
Most React bugs in generated scaffolds are not exotic: state in
the wrong place, effects papering over values that could be
computed, keys that break when a list reorders, and clickable
divs nobody can reach with a keyboard. The patterns below keep
components boring in the best sense.

1. Prefer composition over prop drilling. When a value passes
   through three components that never read it just to reach a
   fourth, the tree is telling you something. Pass the finished
   piece instead: accept `children` (or a named slot prop) and
   let the component that owns the data render the leaf directly.
   A `Card` that renders `{children}` never needs to know about
   `user`, `onSave` or `theme`; the page composes
   `<Card><ProfileForm user={user} /></Card>` and the middle
   layers stay ignorant. Reach for context only when the value is
   genuinely ambient — theme, locale, the signed-in user — and
   read by many leaves; context for one deep prop hides the data
   flow instead of fixing it.

2. Lift state only as far as needed. State belongs in the lowest
   component that all its readers share, and no higher. A toggle
   only one row reads stays in that row; the moment a sibling
   header must show "3 open", the state moves up to their common
   parent — one level, not to the page root and not into a global
   store. State lifted too high re-renders everything below it on
   every keystroke and turns local concerns into everyone's
   business; state kept too low gets duplicated and drifts out of
   sync. When two components need the same value, lift it; when
   only one does, leave it where it lives.

3. Effect discipline: derive, don't sync. If a value can be
   computed from props or state during render, compute it during
   render — do not store it in state and keep it updated with an
   effect. `const openCount = items.filter(i => i.open).length`
   is always right; a `useEffect` that copies that number into
   `setOpenCount` is right only after an extra render, and wrong
   in between. Effects are for synchronising with things outside
   React: subscriptions, timers, the document title, a fetch that
   truly belongs on the client. Every effect you delete is a
   stale-closure bug that cannot happen. (In Next.js, prefer
   fetching on the server over a client effect after mount.)

4. Keys must survive reordering. A `key` is the item's identity,
   not its position. Use the stable id the data already has —
   `key={item.id}` — never the array index for a list that can be
   sorted, filtered or prepended to. With index keys, reordering
   makes React reuse the wrong row's internal state: the expanded
   panel, the half-typed input and the focus all stay glued to
   the position while different data slides underneath. Index
   keys are acceptable only for a list that is rendered once,
   never reordered and holds no per-row state — and if you have
   to argue for it, use the id.

5. Interactive elements must be accessible. Anything clickable
   is a `<button>` (or an `<a href>` when it navigates), never a
   `<div onClick>`: buttons are focusable, respond to Enter and
   Space, and announce themselves to screen readers for free.
   State that sighted users see must be exposed too —
   `aria-expanded` on a disclosure toggle, `aria-pressed` on a
   toggle button, a real `<label>` tied to every input. If you
   find yourself adding `tabIndex`, `role` and a key handler to a
   div, stop: that is a button being rebuilt badly.

Worked example: an FAQ list where each row expands, and a header
shows how many rows are open. First the anti-pattern version —
prop drilling through a wrapper, a synced count, index keys and
a clickable div:

```tsx
function FaqPage({ faqs }: { faqs: Faq[] }) {
  const [open, setOpen] = useState<string[]>([]);
  const [openCount, setOpenCount] = useState(0);
  useEffect(() => { setOpenCount(open.length); }, [open]); // sync
  return (
    <section>
      <h2>{openCount} open</h2>
      <FaqList faqs={faqs} open={open} setOpen={setOpen} />
    </section>
  );
}
// FaqList forwards open/setOpen untouched to each FaqRow, and
// FaqRow renders <div onClick={toggle}> with key={index} upstream.
```

The same UI, with the patterns applied — the count is derived,
rows are composed by the owner, keys are ids, and the toggle is
a real button:

```tsx
function FaqPage({ faqs }: { faqs: Faq[] }) {
  const [open, setOpen] = useState<string[]>([]);
  const openCount = open.length; // derive, don't sync
  const toggle = (id: string) =>
    setOpen(o => o.includes(id) ? o.filter(x => x !== id) : [...o, id]);
  return (
    <section>
      <h2>{openCount} open</h2>
      {faqs.map(faq => (
        <FaqRow key={faq.id} faq={faq}
                open={open.includes(faq.id)}
                onToggle={() => toggle(faq.id)} />
      ))}
    </section>
  );
}

function FaqRow({ faq, open, onToggle }: {
  faq: Faq; open: boolean; onToggle: () => void;
}) {
  return (
    <div>
      <button aria-expanded={open} onClick={onToggle}>
        {faq.question}
      </button>
      {open && <p>{faq.answer}</p>}
    </div>
  );
}
```

Both render the same header and expandable rows. The second has
no wrapper forwarding props it never reads, no effect keeping a
copy of a number render already knows, row state that follows
the question when the list is re-sorted, and a toggle a keyboard
user can actually reach.

Proof check: run the scaffold's own gate first (`npm run build`,
plus its lint/typecheck script if it has one) and click through
the page with the keyboard only — Tab must reach every control
and Enter/Space must activate it. Then test the claims directly:
reorder the list data and confirm expanded rows follow their
items, and delete any effect you suspect of syncing derived
state to see whether the UI still renders correctly without it
(it should). In this repo, also run
`python3 -m unittest tests.selftest` so the shipped-skill loader
test stays green, and `loophalt_scan` on the files you touched.

When NOT to use this skill: it does not replace a state library
or server-cache layer the project already uses — if the scaffold
ships with TanStack Query or Zustand wired in, follow that
setup instead of hand-rolling around it. It is also the wrong
tool for non-React surfaces (plain HTML pages, other frameworks)
and for performance work: composition and state placement fix
correctness and clarity, but a genuinely slow render needs
profiling first, not pattern-matching.

---

Adapted for Hukix from the ECC `react-patterns` skill
(affaan-m/ECC, MIT licence), rewritten from scratch in original
wording for the React/Next.js sites Hukix scaffolds; ECC is
credited as the inspiration, no ECC text is copied.
