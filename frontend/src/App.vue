<template>
  <div id="app">
    <HeaderComponent />
    <main class="main-container">
      <router-view />
    </main>
    <FooterComponent />
  </div>
</template>

<script setup>
import HeaderComponent from "@/components/HeaderComponent.vue";
import FooterComponent from "@/components/FooterComponent.vue";
</script>

<style lang="scss">
#app {
  min-height: 100vh;
  display: grid;
  grid-template-rows: auto 1fr auto;
}

.main-container {
  width: min(1180px, calc(100% - 24px));
  margin: 18px auto 24px;
}
</style>
