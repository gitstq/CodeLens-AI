<script>
  import { onMount } from 'svelte';

  // svelte-002: 未使用 $: 声明响应式
  let count = 0;
  let doubled = count * 2;

  // svelte-004: 未使用的响应式语句
  $: unusedVar = count * 3;

  // svelte-005: 直接 DOM 操作
  onMount(() => {
    document.querySelector('.container').style.color = 'red';
    document.getElementById('app').innerHTML = '<h1>Hello</h1>';
  });

  function increment() {
    count += 1;
  }
</script>

<main class="container">
  <h1>Svelte Counter</h1>

  <!-- svelte-001: each 块缺少 key -->
  {#each items as item}
    <div>{item.name}</div>
  {/each}

  <!-- svelte-010: await 缺少错误处理 -->
  {#await promise}
    <p>Loading...</p>
  {/await}

  <button on:click={increment}>
    Count: {count}
  </button>

  <!-- svelte-008: 事件处理器命名不规范 -->
  <button on:click={doSomething}>Click me</button>
</main>
