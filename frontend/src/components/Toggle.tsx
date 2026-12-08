export default function Toggle(props: { on: boolean; onChange: (v: boolean) => void; label: string; disabled?: boolean }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={props.on}
      aria-label={props.label}
      disabled={props.disabled}
      className={props.on ? "tog" : "tog off"}
      onClick={() => props.onChange(!props.on)}
    />
  );
}
