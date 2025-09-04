<template>
  <div class="max-w-4xl mx-auto">
    <div class="text-center mb-8">
      <h1 class="text-4xl font-bold mb-4">Transcribe Your Audio</h1>
      <p class="text-lg text-base-content/70">Upload an audio file to get started with transcription</p>
    </div>

    <!-- Progress Steps -->
    <div class="mb-8">
      <ul class="steps steps-horizontal w-full">
        <li class="step" :class="{ 'step-primary': currentStep >= 1 }">Upload</li>
        <li class="step" :class="{ 'step-primary': currentStep >= 2 }">Analyze</li>
        <li class="step" :class="{ 'step-primary': currentStep >= 3 }">Process</li>
        <li class="step" :class="{ 'step-primary': currentStep >= 4 }">Transcribe</li>
        <li class="step" :class="{ 'step-primary': currentStep >= 5 }">Complete</li>
      </ul>
    </div>

    <!-- Upload Section -->
    <div v-if="showUpload" class="card bg-base-100 shadow-xl">
      <div class="card-body">
        <h2 class="card-title">Upload Audio File</h2>
        
        <div
          class="upload-dropzone"
          :class="{ 'dragover': isDragging }"
          @dragover.prevent="isDragging = true"
          @dragleave.prevent="isDragging = false"
          @drop.prevent="handleDrop"
          @click="$refs.fileInput?.click()"
        >
          <div class="space-y-4">
            <div class="text-6xl">📁</div>
            <div>
              <h3 class="text-xl font-semibold mb-2">Drop your audio file here</h3>
              <p class="text-base-content/70">or click to browse</p>
            </div>
            <div class="text-sm text-base-content/60">
              Supports: MP3, WAV, M4A, MP4, WEBM, FLAC (Max: {{ maxSizeMB }}MB)
            </div>
          </div>
        </div>

        <input
          ref="fileInput"
          type="file"
          class="hidden"
          accept="audio/*"
          @change="handleFileSelect"
        />

        <div v-if="selectedFile" class="mt-4">
          <div class="alert alert-info">
            <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
              <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clip-rule="evenodd"></path>
            </svg>
            <div>
              <h4 class="font-semibold">File Selected</h4>
              <p>{{ selectedFile.name }} ({{ formatFileSize(selectedFile.size) }})</p>
            </div>
          </div>

          <div class="card-actions justify-end mt-4">
            <button class="btn btn-outline" @click="clearFile">Clear</button>
            <button class="btn btn-primary" @click="uploadFile" :loading="isUploading">
              {{ isUploading ? 'Uploading...' : 'Upload & Analyze' }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Analysis Results -->
    <div v-if="showAnalysis" class="card bg-base-100 shadow-xl">
      <div class="card-body">
        <h2 class="card-title">Audio Analysis</h2>
        
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div class="stat">
            <div class="stat-title">Duration</div>
            <div class="stat-value text-2xl">{{ formatDuration(audioData.duration_sec) }}</div>
          </div>
          
          <div class="stat">
            <div class="stat-title">Format</div>
            <div class="stat-value text-2xl">{{ audioData.original_format?.toUpperCase() }}</div>
          </div>
          
          <div class="stat">
            <div class="stat-title">Sample Rate</div>
            <div class="stat-value text-2xl">{{ audioData.sample_rate }} Hz</div>
          </div>
          
          <div class="stat">
            <div class="stat-title">Quality Score</div>
            <div class="stat-value text-2xl">{{ audioData.quality_score }}/10</div>
          </div>
        </div>

        <!-- Waveform placeholder -->
        <div class="mt-6">
          <h3 class="text-lg font-semibold mb-2">Waveform</h3>
          <div class="bg-base-200 rounded-lg h-32 flex items-center justify-center">
            <div class="text-base-content/50">Waveform will be displayed here</div>
          </div>
        </div>

        <div class="card-actions justify-end mt-6">
          <button class="btn btn-primary" @click="startTranscription">
            Start Transcription
          </button>
        </div>
      </div>
    </div>

    <!-- Processing Progress -->
    <div v-if="isProcessing" :key="forceUpdateKey" class="card bg-base-100 shadow-xl">
      <div class="card-body">
        <h2 class="card-title">
          {{ currentStep === 3 ? 'Processing Audio' : 'Transcribing' }}
        </h2>
        
        <div class="space-y-4">
          <progress class="progress progress-primary w-full" :value="progress" max="100"></progress>
          
          <div class="text-center">
            <div class="text-sm text-base-content/70">{{ progressMessage }}</div>
            <div class="text-xs text-base-content/50 mt-1">{{ progress.toFixed(1) }}% complete</div>
            <!-- Debug: Step={{ currentStep }}, Progress={{ progress }}, Key={{ forceUpdateKey }} -->
          </div>
          
          <!-- Live Transcription Text -->
          <div v-if="liveTranscriptionText" class="space-y-2">
            <h4 class="font-semibold">Live Transcription</h4>
            <div class="bg-base-200 rounded-lg p-4 min-h-20 max-h-40 overflow-y-auto">
              <div class="text-base-content whitespace-pre-wrap">
                {{ liveTranscriptionText }}
                <span class="animate-pulse">|</span>
              </div>
            </div>
          </div>
          
          <!-- Chunk progress -->
          <div v-if="chunks.length > 0" class="space-y-2">
            <h4 class="font-semibold">Chunk Progress</h4>
            <div class="grid grid-cols-1 gap-2 max-h-40 overflow-y-auto">
              <div
                v-for="chunk in chunks"
                :key="chunk.index"
                class="flex items-center justify-between p-2 bg-base-200 rounded"
              >
                <span class="text-sm">Chunk {{ chunk.index + 1 }}</span>
                <div class="flex items-center space-x-2">
                  <span class="text-xs">{{ chunk.seconds.toFixed(1) }}s</span>
                  <div
                    class="badge badge-xs"
                    :class="{
                      'badge-warning': chunk.status === 'queued',
                      'badge-info': chunk.status === 'running',
                      'badge-success': chunk.status === 'done',
                      'badge-error': chunk.status === 'error'
                    }"
                  >
                    {{ chunk.status }}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Results -->
    <div v-if="showComplete" class="space-y-6">
      <div class="card bg-base-100 shadow-xl">
        <div class="card-body">
          <h2 class="card-title">Transcription Complete! 🎉</h2>
          <div class="card-actions justify-end">
            <button class="btn btn-outline" @click="viewResults" :disabled="!transcriptionId">View Results</button>
            <button class="btn btn-primary" @click="startNewTranscription">Start New Transcription</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, triggerRef, computed } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

// State
const currentStep = ref(1)
const isDragging = ref(false)
const selectedFile = ref<File | null>(null)
const isUploading = ref(false)
const audioData = ref<any>(null)
const progress = ref(0)
const progressMessage = ref('')
const chunks = ref<any[]>([])
const transcriptionId = ref<string | null>(null)
const liveTranscriptionText = ref<string>('')
const forceUpdateKey = ref(0)

// Computed properties for better reactivity
const isProcessing = computed(() => currentStep.value >= 3 && currentStep.value <= 4)
const showUpload = computed(() => currentStep.value === 1)
const showAnalysis = computed(() => currentStep.value === 2 && audioData.value)
const showComplete = computed(() => currentStep.value === 5)

// Debug reactive state changes
const updateProgress = async (newProgress: number) => {
  console.log('Updating progress from', progress.value, 'to', newProgress)
  progress.value = newProgress
  forceUpdateKey.value++
  await nextTick()
  console.log('Progress updated to', progress.value, 'DOM updated')
}

const updateCurrentStep = async (newStep: number) => {
  console.log('Updating currentStep from', currentStep.value, 'to', newStep)
  currentStep.value = newStep
  forceUpdateKey.value++
  await nextTick()
  console.log('CurrentStep updated to', currentStep.value, 'DOM updated')
}

// Constants
const maxSizeMB = 25
const supportedFormats = ['audio/mpeg', 'audio/wav', 'audio/mp4', 'audio/webm', 'audio/flac']

// Methods
const handleDrop = (event: DragEvent) => {
  isDragging.value = false
  const files = event.dataTransfer?.files
  if (files && files.length > 0) {
    handleFile(files[0])
  }
}

const handleFileSelect = (event: Event) => {
  const target = event.target as HTMLInputElement
  if (target.files && target.files.length > 0) {
    handleFile(target.files[0])
  }
}

const handleFile = (file: File) => {
  // Validate file type
  if (!supportedFormats.some(format => file.type.startsWith('audio/'))) {
    alert('Please select a valid audio file')
    return
  }

  // Validate file size
  if (file.size > maxSizeMB * 1024 * 1024) {
    alert(`File size must be less than ${maxSizeMB}MB`)
    return
  }

  selectedFile.value = file
}

const clearFile = () => {
  selectedFile.value = null
  updateCurrentStep(1)
  liveTranscriptionText.value = ''
}

const uploadFile = async () => {
  if (!selectedFile.value) return

  isUploading.value = true
  try {
    // Upload file to backend
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    
    const uploadResponse = await fetch('/api/upload', {
      method: 'POST',
      body: formData
    })
    
    if (!uploadResponse.ok) {
      throw new Error('Upload failed')
    }
    
    const uploadResult = await uploadResponse.json()
    console.log('Upload successful:', uploadResult)
    
    // Analyze the uploaded file
    const analysisResponse = await fetch('/api/audio/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ audio_id: uploadResult.audio_id })
    })
    
    if (!analysisResponse.ok) {
      throw new Error('Analysis failed')
    }
    
    const analysisResult = await analysisResponse.json()
    console.log('Analysis successful:', analysisResult)
    
    // Store the analysis data
    audioData.value = {
      audio_id: uploadResult.audio_id,
      ...analysisResult
    }
    
    updateCurrentStep(2)
  } catch (error) {
    console.error('Upload/Analysis failed:', error)
    alert(`Error: ${error.message}`)
  } finally {
    isUploading.value = false
  }
}

const startTranscription = async () => {
  if (!audioData.value?.audio_id) return
  
  // Immediately advance to progress view
  updateCurrentStep(3)
  updateProgress(0)
  progressMessage.value = 'Starting transcription...'
  liveTranscriptionText.value = ''
  
  try {
    // Start transcription job
    const transcribeResponse = await fetch('/api/transcribe/chunked', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ audio_id: audioData.value.audio_id })
    })
    
    if (!transcribeResponse.ok) {
      throw new Error('Failed to start transcription')
    }
    
    const { job_id } = await transcribeResponse.json()
    console.log('Transcription job started:', job_id)
    
    // Connect to SSE for real-time progress
    const eventSource = new EventSource(`/api/transcribe/progress?job_id=${job_id}`)
    
    eventSource.onmessage = async (event) => {
      try {
        const data = JSON.parse(event.data)
        console.log('SSE Event:', data)
        
        switch (data.event) {
          case 'started':
            // Event: started
            progressMessage.value = 'Transcription job started...'
            await updateCurrentStep(3)
            await updateProgress(5)
            break
            
          case 'preparing':
            currentStep.value = 3
            progressMessage.value = data.message || 'Preparing audio...'
            break
            
          case 'processing':
            console.log('Event: processing - updating progress')
            updateCurrentStep(3)
            progressMessage.value = data.message || 'Processing audio...'
            if (data.progress !== undefined) {
              updateProgress(data.progress)
            }
            await nextTick()
            break
            
          case 'chunking':
            progressMessage.value = data.message || 'Splitting into chunks...'
            break
            
          case 'chunk_started':
            console.log('Event: chunk_started - updating transcription state')
            updateCurrentStep(4)
            
            // Find or create chunk
            let chunk = chunks.value.find(c => c.index === data.chunk_index)
            if (!chunk) {
              chunk = {
                index: data.chunk_index,
                status: 'running',
                seconds: data.seconds || 60
              }
              chunks.value.push(chunk)
              // Sort by index
              chunks.value.sort((a, b) => a.index - b.index)
            } else {
              chunk.status = 'running'
            }
            
            progressMessage.value = `Transcribing chunk ${data.chunk_index + 1}...`
            if (data.progress !== undefined) {
              updateProgress(data.progress)
            }
            await nextTick()
            break
            
          case 'chunk_done':
            const doneChunk = chunks.value.find(c => c.index === data.chunk_index)
            if (doneChunk) {
              doneChunk.status = 'done'
            }
            if (data.progress !== undefined) {
              await updateProgress(data.progress)
            }
            // Update live transcription text
            if (data.text_preview) {
              // For multiple chunks, accumulate text
              if (data.chunk_index === 0) {
                liveTranscriptionText.value = data.text_preview
              } else {
                liveTranscriptionText.value += ' ' + data.text_preview
              }
              console.log('Updated live transcription:', data.text_preview)
            }
            break
            
          case 'merge_started':
            updateCurrentStep(4)
            progressMessage.value = data.message || 'Merging transcription segments...'
            if (data.progress !== undefined) {
              updateProgress(data.progress)
            }
            break
            
          case 'merge_done':
            progressMessage.value = 'Transcription complete!'
            if (data.progress !== undefined) {
              updateProgress(data.progress)
            }
            break
            
          case 'complete':
            console.log('Event: complete - transcription finished')
            await updateCurrentStep(5)
            await updateProgress(100)
            progressMessage.value = 'Transcription complete!'
            transcriptionId.value = data.transcription_id
            // Show final transcription text
            if (data.text_preview) {
              liveTranscriptionText.value = data.text_preview
              console.log('Final transcription text:', data.text_preview)
            }
            eventSource.close()
            console.log('Transcription completed, ID:', data.transcription_id)
            await nextTick()
            break
            
          case 'chunk_error':
            // Mark specific chunk as failed but continue
            const errorChunk = chunks.value.find(c => c.index === data.chunk_index)
            if (errorChunk) {
              errorChunk.status = 'error'
            }
            progressMessage.value = `Error in chunk ${data.chunk_index + 1}: ${data.error}`
            console.error('Chunk error:', data.error)
            break
            
          case 'error':
            await updateCurrentStep(5)
            progressMessage.value = 'Error: ' + (data.message || 'Unknown error')
            eventSource.close()
            break
        }
      } catch (error) {
        console.error('Error parsing SSE data:', error)
      }
    }
    
    eventSource.onerror = (error) => {
      console.error('SSE error:', error)
      eventSource.close()
      progressMessage.value = 'Connection error occurred'
    }
    
  } catch (error) {
    console.error('Transcription error:', error)
    alert(`Error: ${error.message}`)
  }
}

// Utility functions
const formatFileSize = (bytes: number): string => {
  if (bytes === 0) return '0 Bytes'
  const k = 1024
  const sizes = ['Bytes', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

const formatDuration = (seconds: number): string => {
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

const viewResults = () => {
  if (transcriptionId.value) {
    router.push(`/results/${transcriptionId.value}`)
  }
}

const startNewTranscription = () => {
  // Reset all state
  updateCurrentStep(1)
  selectedFile.value = null
  audioData.value = null
  updateProgress(0)
  progressMessage.value = ''
  chunks.value = []
  transcriptionId.value = null
  liveTranscriptionText.value = ''
}
</script>