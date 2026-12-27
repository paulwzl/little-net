export async function isSystemHealthy(): Promise<boolean> {
  try {
    const response = await fetch('/api/v1/health')
    return response.ok
  } catch {
    return false
  }
}
