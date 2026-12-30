export const DEFAULT_ALLOWED_MIME = ['audio/wav', 'audio/mpeg', 'audio/webm', 'audio/ogg']
export const DEFAULT_MAX_MB = 25

export function validateAudioFile(
  file: File,
  maxMb: number,
  allowedMime: string[],
): { valid: boolean; error?: string } {
  if (!allowedMime.includes(file.type)) {
    const allowed = allowedMime.join(', ')
    return {
      valid: false,
      error: `File type "${file.type}" is not supported. Allowed types: ${allowed}.`,
    }
  }

  const maxBytes = maxMb * 1024 * 1024
  if (file.size > maxBytes) {
    return {
      valid: false,
      error: `File size ${(file.size / (1024 * 1024)).toFixed(1)} MB exceeds the maximum allowed size of ${maxMb} MB.`,
    }
  }

  return { valid: true }
}
