import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export interface JobState {
  audioId: string | null
  status: 'idle' | 'analyzing' | 'preparing' | 'chunking' | 'transcribing' | 'merging' | 'summarizing' | 'done' | 'error'
  chunks: ChunkState[]
  progress: number // 0-100
  summaryMd: string
  extractJson: any
  error?: string
}

export interface ChunkState {
  index: number
  status: 'queued' | 'running' | 'done' | 'error'
  seconds: number
}

export interface AudioFileData {
  id: string
  filename: string
  duration_sec: number
  original_format: string
  sample_rate: number
  channels: number
  size_bytes: number
  quality_score: number
}

export const useTranscriptionStore = defineStore('transcription', () => {
  // State
  const currentJob = ref<JobState>({
    audioId: null,
    status: 'idle',
    chunks: [],
    progress: 0,
    summaryMd: '',
    extractJson: null
  })

  const audioFiles = ref<AudioFileData[]>([])
  const transcriptions = ref<any[]>([])

  // Getters
  const isProcessing = computed(() => {
    return currentJob.value.status !== 'idle' && 
           currentJob.value.status !== 'done' && 
           currentJob.value.status !== 'error'
  })

  const currentStatusMessage = computed(() => {
    switch (currentJob.value.status) {
      case 'analyzing': return 'Analyzing audio file...'
      case 'preparing': return 'Converting and preparing audio...'
      case 'chunking': return 'Splitting audio into chunks...'
      case 'transcribing': return 'Transcribing audio segments...'
      case 'merging': return 'Merging transcription segments...'
      case 'summarizing': return 'Generating AI summary...'
      case 'done': return 'Transcription complete!'
      case 'error': return 'An error occurred'
      default: return 'Ready'
    }
  })

  // Actions
  const uploadFile = async (file: File): Promise<string> => {
    try {
      const formData = new FormData()
      formData.append('file', file)

      const response = await fetch('/api/upload', {
        method: 'POST',
        body: formData
      })

      if (!response.ok) {
        throw new Error('Upload failed')
      }

      const result = await response.json()
      return result.audio_id
    } catch (error) {
      console.error('Upload error:', error)
      throw error
    }
  }

  const analyzeAudio = async (audioId: string): Promise<AudioFileData> => {
    try {
      const response = await fetch('/api/audio/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ audio_id: audioId })
      })

      if (!response.ok) {
        throw new Error('Analysis failed')
      }

      return await response.json()
    } catch (error) {
      console.error('Analysis error:', error)
      throw error
    }
  }

  const startTranscription = async (audioId: string) => {
    try {
      // Start the transcription job
      const response = await fetch('/api/transcribe/chunked', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ audio_id: audioId })
      })

      if (!response.ok) {
        throw new Error('Transcription start failed')
      }

      const result = await response.json()
      
      // Connect to SSE for progress updates
      const eventSource = new EventSource(`/api/transcribe/progress?job_id=${result.job_id}`)
      
      eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data)
        handleProgressUpdate(data)
      }

      eventSource.onerror = (error) => {
        console.error('SSE error:', error)
        currentJob.value.status = 'error'
        currentJob.value.error = 'Connection lost'
        eventSource.close()
      }

      return result.job_id
    } catch (error) {
      console.error('Transcription error:', error)
      currentJob.value.status = 'error'
      currentJob.value.error = error instanceof Error ? error.message : 'Unknown error'
      throw error
    }
  }

  const handleProgressUpdate = (data: any) => {
    switch (data.event) {
      case 'chunk_started':
        const chunk = currentJob.value.chunks.find(c => c.index === data.chunk_index)
        if (chunk) {
          chunk.status = 'running'
        }
        currentJob.value.status = 'transcribing'
        break

      case 'chunk_done':
        const doneChunk = currentJob.value.chunks.find(c => c.index === data.chunk_index)
        if (doneChunk) {
          doneChunk.status = 'done'
        }
        updateProgress()
        break

      case 'merge_started':
        currentJob.value.status = 'merging'
        break

      case 'merge_done':
        currentJob.value.status = 'summarizing'
        currentJob.value.progress = 90
        break

      case 'error':
        currentJob.value.status = 'error'
        currentJob.value.error = data.message
        break

      case 'complete':
        currentJob.value.status = 'done'
        currentJob.value.progress = 100
        break
    }
  }

  const updateProgress = () => {
    const completedChunks = currentJob.value.chunks.filter(c => c.status === 'done').length
    const totalChunks = currentJob.value.chunks.length
    
    if (totalChunks > 0) {
      currentJob.value.progress = Math.min(85, (completedChunks / totalChunks) * 80)
    }
  }

  const startSummary = async (transcriptionId: string) => {
    try {
      const response = await fetch('/api/summary/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          transcription_id: transcriptionId,
          instructions: 'Generate a comprehensive summary with key points and action items'
        })
      })

      if (!response.ok) {
        throw new Error('Summary generation failed')
      }

      const reader = response.body?.getReader()
      if (!reader) return

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = new TextDecoder().decode(value)
        const lines = chunk.split('\n')

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              
              if (data.type === 'md') {
                currentJob.value.summaryMd += data.payload
              } else if (data.type === 'json') {
                currentJob.value.extractJson = data.payload
              }
            } catch (e) {
              console.error('Parse error:', e)
            }
          }
        }
      }
    } catch (error) {
      console.error('Summary error:', error)
      throw error
    }
  }

  const resetJob = () => {
    currentJob.value = {
      audioId: null,
      status: 'idle',
      chunks: [],
      progress: 0,
      summaryMd: '',
      extractJson: null
    }
  }

  const exportTranscription = async (transcriptionId: string, format: 'txt' | 'md') => {
    try {
      const response = await fetch(`/api/exports/${transcriptionId}?fmt=${format}`)
      
      if (!response.ok) {
        throw new Error('Export failed')
      }

      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `transcription.${format}`
      a.click()
      URL.revokeObjectURL(url)
    } catch (error) {
      console.error('Export error:', error)
      throw error
    }
  }

  return {
    // State
    currentJob,
    audioFiles,
    transcriptions,
    
    // Getters
    isProcessing,
    currentStatusMessage,
    
    // Actions
    uploadFile,
    analyzeAudio,
    startTranscription,
    startSummary,
    resetJob,
    exportTranscription
  }
})