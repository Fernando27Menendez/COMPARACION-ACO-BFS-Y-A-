import time
import tracemalloc
import random
from collections import deque

def bfs_bidirectional_shortest_path(grid_size, obstacles):
    start = (0, 0)
    goal = (grid_size - 1, grid_size - 1)
    
    # Validaciones iniciales
    if start in obstacles or goal in obstacles:
        return float('inf')
    if start == goal:
        return 0

    # Colas para la exploración usando deque para eficiencia
    queue_start = deque([start])
    queue_goal = deque([goal])
    
    # Diccionarios para rastrear los nodos visitados y su costo (distancia)
    visited_start = {start: 0}
    visited_goal = {goal: 0}
    
    # Direcciones: Arriba, Abajo, Izquierda, Derecha
    directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    
    while queue_start and queue_goal:
        # --- Expansión desde el inicio hacia adelante ---
        current_s = queue_start.popleft()
        
        for dx, dy in directions:
            neighbor_s = (current_s[0] + dx, current_s[1] + dy)
            
            # Comprobar límites y obstáculos
            if 0 <= neighbor_s[0] < grid_size and 0 <= neighbor_s[1] < grid_size:
                if neighbor_s not in obstacles and neighbor_s not in visited_start:
                    visited_start[neighbor_s] = visited_start[current_s] + 1
                    queue_start.append(neighbor_s)
                    
                    # Intersección: Si la búsqueda inversa ya visitó este nodo
                    if neighbor_s in visited_goal:
                        return visited_start[neighbor_s] + visited_goal[neighbor_s]

        # --- Expansión desde la meta hacia atrás ---
        current_g = queue_goal.popleft()
        
        for dx, dy in directions:
            neighbor_g = (current_g[0] + dx, current_g[1] + dy)
            
            # Comprobar límites y obstáculos
            if 0 <= neighbor_g[0] < grid_size and 0 <= neighbor_g[1] < grid_size:
                if neighbor_g not in obstacles and neighbor_g not in visited_goal:
                    visited_goal[neighbor_g] = visited_goal[current_g] + 1
                    queue_goal.append(neighbor_g)
                    
                    # Intersección: Si la búsqueda frontal ya visitó este nodo
                    if neighbor_g in visited_start:
                        return visited_goal[neighbor_g] + visited_start[neighbor_g]

    return float('inf') # No hay ruta posible

def run_experiments():
    print(f"{'Cuadricula':<12} | {'Total Nodos':<12} | {'Tiempo (s)':<12} | {'Pico RAM (MB)':<15} | {'Pasos Meta'}")
    print("-" * 75)
    
    # Probaremos con los mismos mapas que en A*
    sizes = [10, 50, 100, 200, 300, 500]
    
    for size in sizes:
        total_nodes = size * size
        
        # Generar un 20% de obstáculos aleatorios
        num_obstacles = int(total_nodes * 0.20)
        obstacles = set()
        while len(obstacles) < num_obstacles:
            obs = (random.randint(0, size - 1), random.randint(0, size - 1))
            if obs != (0, 0) and obs != (size - 1, size - 1):
                obstacles.add(obs)
        
        # Iniciar monitoreo
        tracemalloc.start()
        start_time = time.perf_counter()
        
        # Ejecutar BFS Bidireccional
        cost = bfs_bidirectional_shortest_path(size, obstacles)
        
        # Detener monitoreo
        end_time = time.perf_counter()
        current_ram, peak_ram = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        # Formatear resultados
        time_taken = end_time - start_time
        peak_ram_mb = peak_ram / (1024 * 1024)
        cost_str = str(cost) if cost != float('inf') else "Sin ruta"
        
        grid_str = f"{size}x{size}"
        print(f"{grid_str:<12} | {total_nodes:<12} | {time_taken:<12.5f} | {peak_ram_mb:<15.5f} | {cost_str}")

if __name__ == "__main__":
    run_experiments()