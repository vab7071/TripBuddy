export default function FormField({ label, name, error, hint, as = 'input', children, ...props }) {
  const Tag = as
  return (
    <div className="field">
      <label htmlFor={name}>{label}</label>
      <Tag id={name} name={name} className={error ? 'invalid' : ''} aria-invalid={Boolean(error)} {...props}>
        {children}
      </Tag>
      {error ? <span className="error">{error}</span> : hint && <span className="hint">{hint}</span>}
    </div>
  )
}
