const VARIANTS = {
  primary: 'btn btn-primary',
  secondary: 'btn btn-secondary',
  danger: 'btn btn-danger',
  ghost: 'btn btn-ghost',
}

export function buttonClass(variant = 'primary', className = '') {
  return [VARIANTS[variant] ?? VARIANTS.primary, className].filter(Boolean).join(' ')
}
