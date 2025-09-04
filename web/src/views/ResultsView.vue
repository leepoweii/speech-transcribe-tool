<template>
  <div class="max-w-6xl mx-auto">
    <div class="mb-6">
      <h1 class="text-3xl font-bold mb-2">Transcription Results</h1>
      <div class="breadcrumbs text-sm">
        <ul>
          <li><RouterLink to="/">Home</RouterLink></li>
          <li><RouterLink to="/transcribe">Transcribe</RouterLink></li>
          <li>Results</li>
        </ul>
      </div>
    </div>

    <!-- Loading State -->
    <div v-if="isLoading" class="flex items-center justify-center py-12">
      <div class="text-center">
        <div class="loading loading-spinner loading-lg"></div>
        <div class="mt-4 text-base-content/70">Loading transcription results...</div>
      </div>
    </div>

    <!-- Error State -->
    <div v-else-if="error" class="alert alert-error">
      <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z"></path>
      </svg>
      <span>{{ error }}</span>
    </div>

    <!-- Content -->
    <div v-else class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <!-- Main Content -->
      <div class="lg:col-span-2 space-y-6">
        <!-- Audio Player -->
        <div class="card bg-base-100 shadow-xl">
          <div class="card-body">
            <h2 class="card-title">Audio Player</h2>
            <div class="space-y-4">
              <!-- Waveform -->
              <div class="bg-base-200 rounded-lg h-24 flex items-center justify-center">
                <div class="text-base-content/50">Waveform visualization</div>
              </div>
              
              <!-- Controls -->
              <div class="flex items-center justify-center space-x-4">
                <button class="btn btn-circle btn-outline">
                  <svg class="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
                    <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8 7a1 1 0 012 0v6a1 1 0 11-2 0V7zM12 7a1 1 0 012 0v6a1 1 0 11-2 0V7z" clip-rule="evenodd"></path>
                  </svg>
                </button>
                
                <div class="flex-1">
                  <div class="flex items-center space-x-2 text-sm">
                    <span>0:00</span>
                    <progress class="progress progress-primary flex-1" value="32" max="100"></progress>
                    <span>3:45</span>
                  </div>
                </div>
                
                <div class="dropdown">
                  <div tabindex="0" role="button" class="btn btn-circle btn-outline">1x</div>
                  <ul tabindex="0" class="dropdown-content menu bg-base-100 rounded-box z-[1] w-12 p-2 shadow">
                    <li><a>0.5x</a></li>
                    <li><a>1x</a></li>
                    <li><a>1.5x</a></li>
                    <li><a>2x</a></li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Transcript -->
        <div class="card bg-base-100 shadow-xl">
          <div class="card-body">
            <div class="flex items-center justify-between mb-4">
              <h2 class="card-title">Transcript</h2>
              <div class="dropdown dropdown-end">
                <div tabindex="0" role="button" class="btn btn-outline btn-sm">Export</div>
                <ul tabindex="0" class="dropdown-content menu bg-base-100 rounded-box z-[1] w-32 p-2 shadow">
                  <li><a @click="exportTranscription('txt')">TXT</a></li>
                  <li><a @click="exportTranscription('md')">Markdown</a></li>
                  <li><a class="opacity-50 cursor-not-allowed">SRT</a></li>
                </ul>
              </div>
            </div>
            
            <div class="space-y-2 max-h-96 overflow-y-auto">
              <div
                v-for="segment in transcriptSegments"
                :key="segment.id"
                class="transcript-segment p-3 rounded-lg border border-base-300 hover:bg-base-200 cursor-pointer transition-colors"
                @click="seekToTime(segment.start)"
              >
                <div class="flex items-start space-x-3">
                  <div class="text-xs text-primary font-mono bg-primary/10 px-2 py-1 rounded">
                    {{ formatTime(segment.start) }}
                  </div>
                  <div class="flex-1">
                    <p class="text-sm leading-relaxed">{{ segment.text }}</p>
                    <div class="text-xs text-base-content/60 mt-1">
                      Confidence: {{ (segment.confidence * 100).toFixed(1) }}%
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Sidebar -->
      <div class="space-y-6">
        <!-- Summary -->
        <div class="card bg-base-100 shadow-xl">
          <div class="card-body">
            <h3 class="card-title text-lg">AI Summary</h3>
            <div class="prose prose-sm">
              <p>This is an AI-generated summary of the transcribed audio content. Key topics include technology discussions, project planning, and team coordination strategies.</p>
            </div>
          </div>
        </div>

        <!-- Key Points -->
        <div class="card bg-base-100 shadow-xl">
          <div class="card-body">
            <h3 class="card-title text-lg">Key Points</h3>
            <ul class="space-y-2">
              <li class="flex items-start space-x-2">
                <div class="w-2 h-2 rounded-full bg-primary mt-2 flex-shrink-0"></div>
                <span class="text-sm">Project timeline discussion and milestone planning</span>
              </li>
              <li class="flex items-start space-x-2">
                <div class="w-2 h-2 rounded-full bg-primary mt-2 flex-shrink-0"></div>
                <span class="text-sm">Technology stack decisions and architecture review</span>
              </li>
              <li class="flex items-start space-x-2">
                <div class="w-2 h-2 rounded-full bg-primary mt-2 flex-shrink-0"></div>
                <span class="text-sm">Team coordination and communication protocols</span>
              </li>
            </ul>
          </div>
        </div>

        <!-- Action Items -->
        <div class="card bg-base-100 shadow-xl">
          <div class="card-body">
            <h3 class="card-title text-lg">Action Items</h3>
            <div class="space-y-3">
              <div class="flex items-start space-x-3">
                <input type="checkbox" class="checkbox checkbox-primary mt-0.5" />
                <div class="flex-1">
                  <p class="text-sm font-medium">Finalize API documentation</p>
                  <p class="text-xs text-base-content/60">Due: Next week</p>
                </div>
              </div>
              
              <div class="flex items-start space-x-3">
                <input type="checkbox" class="checkbox checkbox-primary mt-0.5" />
                <div class="flex-1">
                  <p class="text-sm font-medium">Schedule team review meeting</p>
                  <p class="text-xs text-base-content/60">Due: Friday</p>
                </div>
              </div>
              
              <div class="flex items-start space-x-3">
                <input type="checkbox" class="checkbox checkbox-primary mt-0.5" checked />
                <div class="flex-1">
                  <p class="text-sm font-medium line-through">Update project repository</p>
                  <p class="text-xs text-base-content/60">Completed</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Stats -->
        <div class="card bg-base-100 shadow-xl">
          <div class="card-body">
            <h3 class="card-title text-lg">Statistics</h3>
            <div class="stats stats-vertical">
              <div class="stat px-0">
                <div class="stat-title text-xs">Words</div>
                <div class="stat-value text-lg">1,247</div>
              </div>
              
              <div class="stat px-0">
                <div class="stat-title text-xs">Speaking Time</div>
                <div class="stat-value text-lg">3:24</div>
              </div>
              
              <div class="stat px-0">
                <div class="stat-title text-xs">Avg Confidence</div>
                <div class="stat-value text-lg">94.2%</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

const route = useRoute()

interface TranscriptSegment {
  id: number
  start: number
  end: number
  text: string
  confidence: number
}

// State
const transcriptSegments = ref<TranscriptSegment[]>([])
const transcription = ref<any>(null)
const summary = ref<any>(null)
const isLoading = ref(true)
const error = ref<string | null>(null)

const formatTime = (seconds: number): string => {
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

const seekToTime = (time: number) => {
  console.log(`Seeking to ${time}s`)
  // TODO: Implement audio player seek functionality
}

// Load transcription data
const loadTranscription = async () => {
  const transcriptionId = route.params.id as string
  if (!transcriptionId) {
    error.value = 'No transcription ID provided'
    isLoading.value = false
    return
  }

  try {
    // First, we need an API endpoint to get transcription by ID
    // For now, let's use mock data but in the correct format
    
    // Try to fetch real data from API first
    try {
      const response = await fetch(`/api/transcribe/transcription/${transcriptionId}`)
      if (response.ok) {
        const realData = await response.json()
        // Real transcription data received
        transcription.value = realData
        
        // Convert to UI format
        if (realData.segments && realData.segments.length > 0) {
          transcriptSegments.value = realData.segments.map((segment: any, index: number) => ({
            id: index + 1,
            start: segment.start || 0,
            end: segment.end || 0,
            text: segment.text || '',
            confidence: segment.confidence || 0.95
          }))
        } else if (realData.text) {
          // If no segments but we have text, create a single segment
          transcriptSegments.value = [{
            id: 1,
            start: 0,
            end: 0,
            text: realData.text,
            confidence: 0.95
          }]
        } else {
          transcriptSegments.value = []
        }
        
        // Try to get summary data
        try {
          const summaryResponse = await fetch(`/api/summary/transcription/${transcriptionId}`)
          if (summaryResponse.ok) {
            const summaryData = await summaryResponse.json()
            if (summaryData.summaries && summaryData.summaries.length > 0) {
              summary.value = summaryData.summaries[0]
            }
          }
        } catch (err) {
          console.log('No summary found, using mock data')
        }
        
        // Using real data
        return // Use real data
      }
    } catch (err) {
      // API call failed, using mock data
    }
    
    // Falling back to mock data
    // Fallback to mock data if API fails
    await new Promise(resolve => setTimeout(resolve, 1000))
    transcription.value = {
      id: transcriptionId,
      audio_id: 'sample-audio-id',
      model: 'gpt-4o-transcribe',
      language: 'en',
      text: "Hello everyone, and welcome to today's project review meeting. We'll be discussing the progress on our speech transcription tool and planning the next steps. First, let's review the backend development. The FastAPI implementation is complete with all database models in place, and we've successfully integrated PostgreSQL storage.",
      tokens: 156,
      segments: [
        {
          start: 0.5,
          end: 8.2,
          text: "Hello everyone, and welcome to today's project review meeting. We'll be discussing the progress on our speech transcription tool and planning the next steps.",
          confidence: 0.96
        },
        {
          start: 8.7,
          end: 18.3,
          text: "First, let's review the backend development. The FastAPI implementation is complete with all database models in place, and we've successfully integrated PostgreSQL storage.",
          confidence: 0.94
        },
        {
          start: 19.1,
          end: 28.9,
          text: "The frontend development is now in progress. We're using Vue 3 with TypeScript, Tailwind CSS, and DaisyUI for a modern, responsive interface.",
          confidence: 0.92
        }
      ],
      created_at: new Date().toISOString()
    }

    // Convert segments to the format expected by the UI
    transcriptSegments.value = transcription.value.segments.map((segment: any, index: number) => ({
      id: index + 1,
      start: segment.start,
      end: segment.end,
      text: segment.text,
      confidence: segment.confidence || 0.95
    }))

    // Mock summary data
    summary.value = {
      summary_md: "## Overview\n\nThis transcription covers a project review meeting discussing progress on a speech transcription tool.\n\n## Key Points\n- Backend development complete with FastAPI\n- PostgreSQL integration successful\n- Frontend development in progress with Vue 3",
      extract_json: {
        topics: ["Project Review", "Backend Development", "Frontend Development"],
        action_items: [
          {
            who: "Development Team",
            what: "Complete frontend integration",
            due: "Next week",
            ref: [[19.1, 28.9]]
          }
        ]
      }
    }
    
  } catch (err) {
    error.value = `Failed to load transcription: ${err}`
  } finally {
    isLoading.value = false
  }
}

const exportTranscription = async (format: 'txt' | 'md') => {
  const transcriptionId = route.params.id as string
  if (!transcriptionId) return
  
  try {
    const response = await fetch(`/api/exports/${transcriptionId}?fmt=${format}`)
    if (!response.ok) throw new Error('Export failed')
    
    const blob = await response.blob()
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `transcription.${format}`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    window.URL.revokeObjectURL(url)
  } catch (err) {
    console.error('Export failed:', err)
    alert('Export failed. Please try again.')
  }
}

onMounted(() => {
  loadTranscription()
})
</script>