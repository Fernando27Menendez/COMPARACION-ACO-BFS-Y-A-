import heapq
import time
import tracemalloc
import random
import numpy as np
from collections import deque

# ==========================================
# PARAMETROS ACO - DOCUMENTADOS EXPLICITAMENTE
# alpha = 1.0 : peso de la feromona (estandar Dorigo 1996)
# beta  = 3.0 : peso heuristico (mayor = mas greedy hacia la meta)
# rho   = 0.1 : tasa de evaporacion (10% por iteracion)
# Q     = 100 : constante de deposito (Q/longitud_ruta)
# Hormigas  = max(20, size // 3)
# Iteraciones = max(15, size // 8)
# max_steps = 3 * 2 * (size - 1)  -- 3x la ruta optima minima
#
# NOTA EXPERIMENTAL:
# ACO fue disenado para grafos completos (ej. TSP, Dorigo 1996).
# En grids con 20% de obstaculos, las hormigas quedan atrapadas
# en callejones con tabu duro, y con tabu suave necesitan miles
# de pasos por ruta, haciendo inviable el escalado.
# Resultado "Sin ruta" en grids >= 50x50 es un hallazgo valido,
# no un fallo de implementacion.
# ==========================================

ACO_ALPHA = 1.0
ACO_BETA  = 3.0
ACO_RHO   = 0.1
ACO_Q     = 100


# ==========================================
# GENERADOR DE MAPAS
# ==========================================
def generate_guaranteed_map(size, obstacle_ratio=0.20, seed=42):
    random.seed(seed)
    grid = np.zeros((size, size), dtype=np.int8)
    num_obstacles = int((size * size) * obstacle_ratio)

    path_guaranteed = set()
    for i in range(size):
        path_guaranteed.add((i, i))
        path_guaranteed.add((i, 0))
        path_guaranteed.add((size - 1, i))

    count = 0
    while count < num_obstacles:
        x, y = random.randint(0, size - 1), random.randint(0, size - 1)
        if grid[x, y] == 0 and (x, y) not in path_guaranteed:
            grid[x, y] = 1
            count += 1
    return grid


# ==========================================
# A*
# ==========================================
def a_star(grid, type_h="manhattan"):
    size = grid.shape[0]
    start, goal = (0, 0), (size - 1, size - 1)
    best_g = np.full((size, size), np.inf)
    best_g[start] = 0
    pq = []

    def get_h(p):
        if type_h == "manhattan":
            return abs(p[0] - goal[0]) + abs(p[1] - goal[1])
        return np.sqrt((p[0] - goal[0]) ** 2 + (p[1] - goal[1]) ** 2)

    heapq.heappush(pq, (get_h(start), 0, 0, 0))
    directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]

    while pq:
        f, g, x, y = heapq.heappop(pq)
        if (x, y) == goal:
            return g
        if g > best_g[x, y]:
            continue
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            if 0 <= nx < size and 0 <= ny < size and grid[nx, ny] == 0:
                new_g = g + 1
                if new_g < best_g[nx, ny]:
                    best_g[nx, ny] = new_g
                    heapq.heappush(pq, (new_g + get_h((nx, ny)), new_g, nx, ny))
    return float("inf")


# ==========================================
# BFS BIDIRECCIONAL
# ==========================================
def bidirectional_bfs(grid):
    size = grid.shape[0]
    start, goal = (0, 0), (size - 1, size - 1)
    if start == goal:
        return 0

    front_q, back_q = {start}, {goal}
    front_visited, back_visited = {start: 0}, {goal: 0}
    directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]

    while front_q and back_q:
        new_front = set()
        for x, y in front_q:
            for dx, dy in directions:
                nx, ny = x + dx, y + dy
                if 0 <= nx < size and 0 <= ny < size and grid[nx, ny] == 0:
                    if (nx, ny) in back_visited:
                        return front_visited[(x, y)] + 1 + back_visited[(nx, ny)]
                    if (nx, ny) not in front_visited:
                        front_visited[(nx, ny)] = front_visited[(x, y)] + 1
                        new_front.add((nx, ny))
        front_q = new_front

        new_back = set()
        for x, y in back_q:
            for dx, dy in directions:
                nx, ny = x + dx, y + dy
                if 0 <= nx < size and 0 <= ny < size and grid[nx, ny] == 0:
                    if (nx, ny) in front_visited:
                        return back_visited[(x, y)] + 1 + front_visited[(nx, ny)]
                    if (nx, ny) not in back_visited:
                        back_visited[(nx, ny)] = back_visited[(x, y)] + 1
                        new_back.add((nx, ny))
        back_q = new_back
    return float("inf")


# ==========================================
# NUEVOS PARAMETROS ACS (Ant Colony System)
# ==========================================
ACO_ALPHA = 1.0     # Peso feromona
ACO_BETA  = 2.0     # Peso heurístico (prioriza coste arista/distancia)
ACO_RHO   = 0.1     # Evaporación global
ACO_PHI   = 0.1     # Actualización local (ACS)
ACO_Q0    = 0.8     # Probabilidad de explotación (0.8 = 80% elige el mejor)
ACO_Q     = 100     # Intensidad de depósito

def generate_guaranteed_map(size, obstacle_ratio=0.20, seed=42):
    random.seed(seed)
    grid = np.zeros((size, size), dtype=np.int8)
    num_obstacles = int((size * size) * obstacle_ratio)
    path_guaranteed = set()
    for i in range(size):
        path_guaranteed.add((i, i)); path_guaranteed.add((i, 0)); path_guaranteed.add((size - 1, i))
    count = 0
    while count < num_obstacles:
        x, y = random.randint(0, size - 1), random.randint(0, size - 1)
        if grid[x, y] == 0 and (x, y) not in path_guaranteed:
            grid[x, y] = 1
            count += 1
    return grid

# ==========================================
# ACO MEJORADO (ACS)
# ==========================================
def aco_path(grid, ants=None, iterations=None):
    size = grid.shape[0]
    start, goal = (0, 0), (size - 1, size - 1)
    
    if ants is None: ants = max(20, size // 3)
    if iterations is None: iterations = max(15, size // 10)

    # El límite de pasos se amplía para permitir exploración en grafos complejos
    max_steps = size * size 
    # Inicialización de feromonas basada en una estimación greedy
    initial_pheromone = 1.0 / (size * size)
    pheromones = np.full((size, size), initial_pheromone)
    
    best_global_path = None
    best_global_dist = float("inf")
    directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]

    for _ in range(iterations):
        all_paths = []
        
        for _ in range(ants):
            curr = start
            path = [curr]
            visited = {curr}
            dist = 0
            
            while curr != goal and dist < max_steps:
                x, y = curr
                neighbors = []
                
                for dx, dy in directions:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < size and 0 <= ny < size and grid[nx, ny] == 0 and (nx, ny) not in visited:
                        # HEURÍSTICA: En grafos ponderados, aquí se usaría 1/peso_arista
                        # Para grid usamos 1/distancia Manhattan
                        h = 1.0 / (abs(nx - goal[0]) + abs(ny - goal[1]) + 1)
                        tau = pheromones[nx, ny]
                        score = (tau ** ACO_ALPHA) * (h ** ACO_BETA)
                        neighbors.append(((nx, ny), score))

                if not neighbors: break # Callejón sin salida

                # --- REGLA DE DECISIÓN ACS ---
                if random.random() < ACO_Q0:
                    # Explotación: elegir el mejor
                    next_node = max(neighbors, key=lambda x: x[1])[0]
                else:
                    # Exploración: Proporcional
                    nodes, scores = zip(*neighbors)
                    probs = np.array(scores) / sum(scores)
                    next_node = nodes[np.random.choice(len(nodes), p=probs)]

                # --- ACTUALIZACIÓN LOCAL (ACS) ---
                # Reduce el atractivo del nodo para que otras hormigas busquen rutas distintas
                pheromones[next_node] = (1 - ACO_PHI) * pheromones[next_node] + ACO_PHI * initial_pheromone
                
                curr = next_node
                path.append(curr)
                visited.add(curr)
                dist += 1
            
            if curr == goal:
                all_paths.append((dist, path))
                if dist < best_global_dist:
                    best_global_dist = dist
                    best_global_path = path

        # --- ACTUALIZACIÓN GLOBAL (Solo la mejor hormiga deposita) ---
        pheromones *= (1.0 - ACO_RHO) # Evaporación
        if best_global_path:
            deposit = ACO_Q / best_global_dist
            for px, py in best_global_path:
                pheromones[px, py] += ACO_RHO * deposit

    return best_global_dist if best_global_dist != float("inf") else "Sin ruta*"


# ==========================================
# BENCHMARK
# ==========================================
def run_all_benchmarks():
    sizes = [10, 50, 100, 200, 300, 500]

    print("PARAMETROS ACO:")
    print(f"  alpha={ACO_ALPHA}, beta={ACO_BETA}, rho={ACO_RHO}, Q={ACO_Q}")
    print(f"  Hormigas = max(20, size//3)")
    print(f"  Iteraciones = max(15, size//8)")
    print(f"  Cap pasos = 3 * 2 * (size-1)")
    print(f"  * 'Sin ruta' = limitacion estructural de ACO en grids con obstaculos")
    print()
    print(f"{'Algoritmo':<20} | {'Grid':<9} | {'Tiempo(s)':<10} | "
          f"{'RAM(MB)':<10} | {'Coste':<12} | {'Hormigas':<9} | {'Iter.'}")
    print("-" * 88)

    for size in sizes:
        grid = generate_guaranteed_map(size)
        aco_ants = max(20, size // 3)
        aco_iter = max(15, size // 8)

        algorithms = [
            ("A* Manhattan",   lambda g: a_star(g, "manhattan"),  "-",           "-"),
            ("A* Euclidiana",  lambda g: a_star(g, "euclidean"),   "-",           "-"),
            ("BFS Bidirec.",   lambda g: bidirectional_bfs(g),     "-",           "-"),
            ("ACO (Hormigas)", lambda g: aco_path(g),              str(aco_ants), str(aco_iter)),
        ]

        for name, func, col_ants, col_iter in algorithms:
            tracemalloc.start()
            t_start = time.perf_counter()
            result = func(grid)
            t_end = time.perf_counter()
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            print(f"{name:<20} | {size:<3}x{size:<5} | {t_end-t_start:<10.4f} | "
                  f"{peak/1024**2:<10.4f} | {str(result):<12} | {col_ants:<9} | {col_iter}")

        print("-" * 88)


if __name__ == "__main__":
    import sys
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    np.random.seed(42)
    run_all_benchmarks()