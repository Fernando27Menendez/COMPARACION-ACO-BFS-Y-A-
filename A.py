import heapq
import time
import tracemalloc
import random
import numpy as np

# ==========================================
# GENERADOR DE MAPAS DETERMINISTA CON NUMPY
# ==========================================
def generate_deterministic_map(size, obstacle_ratio=0.20, seed=42):
    random.seed(seed)
    # 0 = Libre, 1 = Obstáculo
    grid = np.zeros((size, size), dtype=np.int8)
    
    num_obstacles = int((size * size) * obstacle_ratio)
    
    # Zonas seguras (Inicio y Meta)
    safe_zone = {(0, 0), (0, 1), (1, 0), 
                 (size-1, size-1), (size-1, size-2), (size-2, size-1)}
    
    count = 0
    while count < num_obstacles:
        x, y = random.randint(0, size - 1), random.randint(0, size - 1)
        if grid[x, y] == 0 and (x, y) not in safe_zone:
            grid[x, y] = 1
            count += 1
    return grid

# ==========================================
# ALGORITMO A* OPTIMIZADO
# ==========================================
def a_star_numpy(grid):
    size = grid.shape[0]
    start = (0, 0)
    goal = (size - 1, size - 1)
    
    # Matriz de costos g inicializada en infinito
    best_g = np.full((size, size), np.inf)
    best_g[start] = 0
    
    # Priority Queue: (f, g, x, y)
    pq = []
    # h inicial (Manhattan)
    h_init = (size - 1) + (size - 1)
    heapq.heappush(pq, (h_init, 0, 0, 0))
    
    directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    
    while pq:
        f, g, x, y = heapq.heappop(pq)
        
        if (x, y) == goal:
            return g
            
        if g > best_g[x, y]:
            continue
            
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            
            if 0 <= nx < size and 0 <= ny < size:
                if grid[nx, ny] == 0: # Si no es obstáculo
                    new_g = g + 1
                    if new_g < best_g[nx, ny]:
                        best_g[nx, ny] = new_g
                        h = abs(nx - goal[0]) + abs(ny - goal[1])
                        heapq.heappush(pq, (new_g + h, new_g, nx, ny))
                        
    return float('inf')

# ==========================================
# EJECUCIÓN DE EXPERIMENTOS
# ==========================================
def run_experiments():
    # Encabezado de la tabla
    header = f"{'Cuadricula':<12} | {'Tiempo (s)':<12} | {'RAM Pico (MB)':<15} | {'Pasos Meta'}"
    print(header)
    print("-" * len(header))
    
    sizes = [10, 50, 100, 200, 300, 500]
    
    for size in sizes:
        # Generar mapa
        grid = generate_deterministic_map(size)
        
        # Iniciar métricas
        tracemalloc.start()
        start_t = time.perf_counter()
        
        # Ejecutar algoritmo
        res = a_star_numpy(grid)
        
        # Finalizar métricas
        end_t = time.perf_counter()
        _, peak_ram = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        # Formatear salida
        grid_label = f"{size}x{size}"
        tiempo = end_t - start_t
        ram_mb = peak_ram / (1024 * 1024)
        pasos = res if res != float('inf') else "Sin ruta"
        
        print(f"{grid_label:<12} | {tiempo:<12.5f} | {ram_mb:<15.5f} | {pasos}")

if __name__ == "__main__":
    run_experiments()