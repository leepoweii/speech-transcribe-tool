<template>
  <div class="hero min-h-[80vh]">
    <div class="hero-content text-center">
      <div class="max-w-md">
        <h1 class="text-5xl font-bold text-primary">
          🎙️ Speech Transcriber
        </h1>
        <p class="py-6 text-lg">
          Transform your audio files into accurate transcriptions with AI-powered technology. 
          Support for multiple formats, real-time processing, and intelligent summaries.
        </p>
        
        <div class="space-y-4">
          <RouterLink to="/transcribe" class="btn btn-primary btn-lg">
            Start Transcribing
            <svg class="w-5 h-5 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5-5 5M6 7l5 5-5 5"></path>
            </svg>
          </RouterLink>
          
          <div class="divider">OR</div>
          
          <button class="btn btn-outline btn-lg" @click="showDemo = true">
            View Demo
          </button>
        </div>
      </div>
    </div>
  </div>

  <!-- Features Section -->
  <div class="py-16 bg-base-200">
    <div class="container mx-auto px-4">
      <h2 class="text-3xl font-bold text-center mb-12">Features</h2>
      
      <div class="grid grid-cols-1 md:grid-cols-3 gap-8">
        <div class="card bg-base-100 shadow-xl">
          <div class="card-body items-center text-center">
            <div class="text-4xl mb-4">🚀</div>
            <h3 class="card-title">Fast Processing</h3>
            <p>Upload and get transcriptions in minutes, not hours. Powered by cutting-edge AI technology.</p>
          </div>
        </div>

        <div class="card bg-base-100 shadow-xl">
          <div class="card-body items-center text-center">
            <div class="text-4xl mb-4">🎯</div>
            <h3 class="card-title">High Accuracy</h3>
            <p>Advanced speech recognition with support for multiple languages and accents.</p>
          </div>
        </div>

        <div class="card bg-base-100 shadow-xl">
          <div class="card-body items-center text-center">
            <div class="text-4xl mb-4">📊</div>
            <h3 class="card-title">Smart Summaries</h3>
            <p>Get AI-generated summaries, key points, and action items from your transcriptions.</p>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- Supported Formats -->
  <div class="py-16">
    <div class="container mx-auto px-4 text-center">
      <h2 class="text-3xl font-bold mb-8">Supported Formats</h2>
      <div class="flex flex-wrap justify-center gap-4">
        <div class="badge badge-outline badge-lg">MP3</div>
        <div class="badge badge-outline badge-lg">WAV</div>
        <div class="badge badge-outline badge-lg">M4A</div>
        <div class="badge badge-outline badge-lg">MP4</div>
        <div class="badge badge-outline badge-lg">WEBM</div>
        <div class="badge badge-outline badge-lg">FLAC</div>
      </div>
    </div>
  </div>

  <!-- Demo Modal -->
  <div v-if="showDemo" class="modal modal-open">
    <div class="modal-box max-w-4xl">
      <h3 class="font-bold text-lg mb-4">Demo Video</h3>
      <div class="aspect-video bg-base-200 rounded-lg flex items-center justify-center">
        <div class="text-center">
          <div class="text-6xl mb-4">🎬</div>
          <p class="text-lg">Demo video coming soon!</p>
        </div>
      </div>
      <div class="modal-action">
        <button class="btn" @click="showDemo = false">Close</button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink } from 'vue-router'

const showDemo = ref(false)
</script>