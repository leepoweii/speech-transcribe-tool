<template>
  <div id="app" class="min-h-screen bg-base-100">
    <div class="navbar bg-base-200 shadow-lg">
      <div class="navbar-start">
        <RouterLink to="/" class="btn btn-ghost text-xl">
          <span class="text-primary">🎙️</span>
          Speech Transcriber
        </RouterLink>
      </div>
      
      <div class="navbar-center">
        <!-- Navigation links -->
        <div class="hidden lg:flex">
          <ul class="menu menu-horizontal px-1">
            <li><RouterLink to="/" class="btn btn-ghost">Home</RouterLink></li>
            <li><RouterLink to="/transcribe" class="btn btn-ghost">Transcribe</RouterLink></li>
          </ul>
        </div>
      </div>

      <div class="navbar-end">
        <!-- Theme toggle -->
        <label class="swap swap-rotate btn btn-ghost btn-circle">
          <input type="checkbox" class="theme-controller" value="dark" />
          <svg class="swap-off fill-current w-6 h-6" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
            <path d="M21.64,13a1,1,0,0,0-1.05-.68,8.5,8.5,0,0,1-3.37.73A8.15,8.15,0,0,1,9.08,5.49a8.59,8.59,0,0,1,.25-2A1,1,0,0,0,8,2.36,10.14,10.14,0,1,0,22,14.05,1,1,0,0,0,21.64,13Zm-9.5,6.69A8.14,8.14,0,0,1,7.08,5.22v.27A10.15,10.15,0,0,0,17.22,15.63a9.79,9.79,0,0,0,2.1-.22A8.11,8.11,0,0,1,12.14,19.73Z"/>
          </svg>
          <svg class="swap-on fill-current w-6 h-6" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
            <path d="M12,18.5A6.5,6.5,0,1,1,18.5,12,6.51,6.51,0,0,1,12,18.5ZM12,2A1,1,0,0,0,11,3V4a1,1,0,0,0,2,0V3A1,1,0,0,0,12,2ZM21,11H20a1,1,0,0,0,0,2h1a1,1,0,0,0,0-2ZM4,11H3a1,1,0,0,0,0,2H4a1,1,0,0,0,0-2ZM18.36,6.64a1,1,0,0,0-1.41,0l-.71.71a1,1,0,1,0,1.41,1.41l.71-.71A1,1,0,0,0,18.36,6.64ZM6.64,18.36a1,1,0,0,0,1.41,0l.71-.71a1,1,0,1,0-1.41-1.41l-.71.71A1,1,0,0,0,6.64,18.36ZM17.66,17.66a1,1,0,0,0-1.41,1.41l.71.71a1,1,0,0,0,1.41-1.41ZM5.64,5.64A1,1,0,0,0,7.05,7.05l-.71.71A1,1,0,1,0,4.93,6.34Z"/>
          </svg>
        </label>
        
        <!-- User menu -->
        <div class="dropdown dropdown-end">
          <div tabindex="0" role="button" class="btn btn-ghost btn-circle avatar">
            <div class="w-8 rounded-full bg-primary text-primary-content flex items-center justify-center">
              <span class="text-sm">U</span>
            </div>
          </div>
          <ul tabindex="0" class="menu dropdown-content z-[1] p-2 shadow bg-base-200 rounded-box w-52 mt-4">
            <li><a>Profile</a></li>
            <li><a>Settings</a></li>
            <li><a>Logout</a></li>
          </ul>
        </div>
      </div>
    </div>

    <main class="container mx-auto p-4">
      <RouterView />
    </main>

    <!-- Footer -->
    <footer class="footer footer-center p-4 bg-base-300 text-base-content mt-auto">
      <div>
        <p>© 2024 Speech Transcription Tool - Built with Vue 3 + FastAPI</p>
      </div>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
import { onMounted } from 'vue'

// Initialize theme from localStorage
onMounted(() => {
  const savedTheme = localStorage.getItem('theme') || 'light'
  document.documentElement.setAttribute('data-theme', savedTheme)
  
  // Listen for theme changes
  const themeController = document.querySelector('.theme-controller') as HTMLInputElement
  if (themeController) {
    themeController.checked = savedTheme === 'dark'
    themeController.addEventListener('change', (e) => {
      const theme = (e.target as HTMLInputElement).checked ? 'dark' : 'light'
      document.documentElement.setAttribute('data-theme', theme)
      localStorage.setItem('theme', theme)
    })
  }
})
</script>

<style>
#app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

main {
  flex: 1;
}
</style>