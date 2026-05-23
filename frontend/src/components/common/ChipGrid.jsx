export function ChipGrid({ items, selected, label, id, onToggle }) {
  return (
    <div className="chips">
      {items.map((item) => (
        <button key={id(item)} className={`chip ${selected.includes(id(item)) ? "sel" : ""}`} onClick={() => onToggle(id(item))}>
          {label(item)}
        </button>
      ))}
    </div>
  );
}
