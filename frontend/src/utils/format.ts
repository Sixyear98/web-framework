export function formatBytes(bytes: number) {
  return (bytes / 1024 / 1024).toFixed(1) + ' MB'
}

export function formatUptime(ms: number) {
  const seconds = Math.floor(ms / 1000)
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  return `${h} 小时 ${m} 分钟`
}
