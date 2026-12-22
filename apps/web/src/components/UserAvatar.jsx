export default function UserAvatar({ name, picture, size = "medium", className = "" }) {
  const initials = name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();

  return (
    <span className={`user-avatar user-avatar--${size} ${className}`} aria-label={`${name} profile`}>
      {picture ? <img src={picture} alt="" /> : initials}
    </span>
  );
}
