// Tells the server the local time zone, so that "today" is right.
document.cookie =
  `timezone=${Intl.DateTimeFormat().resolvedOptions().timeZone}; path=/; max-age=31536000; samesite=strict`;
