import time
import tracemalloc
import random

# ==========================================
# GENERADOR DE MAPAS DETERMINISTA
# ==========================================
def generate_deterministic_obstacles(size, obstacle_ratio=0.20, seed=42):
    """
    Genera siempre el mismo patrón de obstáculos para un tamaño dado usando una semilla.
    Incluye una zona segura para evitar que el inicio o el fin queden bloqueados.
    """
    random.seed(seed) # Fijamos la semilla matemática
    
    total_nodes = size * size
    num_obstacles = int(total_nodes * obstacle_ratio)
    obstacles = set()
    
    # Zonas libres garantizadas (Inicio y Meta y sus casillas adyacentes)
    safe_zone = {
        (0, 0), (0, 1), (1, 0), (1, 1),
        (size - 1, size - 1), (size - 1, size - 2), (size - 2, size - 1), (size - 2, size - 2)
    }
    
    while len(obstacles) < num_obstacles:
        obs = (random.randint(0, size - 1), random.randint(0, size - 1))
        # Solo agregamos el obstáculo si no cae en la zona segura
        if obs not in safe_zone:
            obstacles.add(obs)
            
    return obstacles

# ==========================================
# ALGORITMO ACO
# ==========================================
def distance(p1, p2):
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])

def aco_shortest_path(grid_size, obstacles, num_ants=50, iterations=100):
    start = (0, 0)
    goal = (grid_size - 1, grid_size - 1)

    if start in obstacles or goal in obstacles:
        return float('inf')

    # Parámetros ACO
    alpha = 1.0       # Importancia de la feromona
    beta = 2.0        # Importancia de la heurística
    evaporation = 0.5 # Tasa de evaporación (0 a 1)
    Q = 100           # Factor constante para el depósito de feromonas

    # Inicializar matriz de feromonas
    pheromones = {}
    for r in range(grid_size):
        for c in range(grid_size):
            if (r, c) not in obstacles:
                pheromones[(r, c)] = 1.0

    directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    global_best_path_length = float('inf')

    # FIX 2: max_steps aumentado para grillas grandes
    max_steps = grid_size * grid_size * 3

    for _ in range(iterations):
        all_paths = []

        for _ in range(num_ants):
            current = start
            path = [current]
            # FIX 1: visit_count en lugar de visited set estricto
            # Permite revisitar nodos (necesario para rodear obstáculos)
            # pero limita cuántas veces para evitar loops infinitos
            visit_count = {current: 1}
            reached_goal = False

            for _ in range(max_steps):
                if current == goal:
                    reached_goal = True
                    break

                # Evaluar vecinos posibles
                valid_neighbors = []
                for dx, dy in directions:
                    nxt = (current[0] + dx, current[1] + dy)
                    if 0 <= nxt[0] < grid_size and 0 <= nxt[1] < grid_size:
                        if nxt not in obstacles:
                            # Permitir revisitar hasta 3 veces (evita loops infinitos)
                            if visit_count.get(nxt, 0) < 3:
                                valid_neighbors.append(nxt)

                if not valid_neighbors:
                    break  # Hormiga completamente atrapada

                # Calcular probabilidades (Ruleta)
                probabilities = []
                total_prob = 0

                for nxt in valid_neighbors:
                    tau = pheromones.get(nxt, 1.0) ** alpha
                    dist_to_goal = distance(nxt, goal)
                    eta = (1.0 / dist_to_goal if dist_to_goal > 0 else 10.0) ** beta

                    # FIX 1b: penalizar nodos ya visitados para desincentivar loops
                    visits = visit_count.get(nxt, 0)
                    penalty = 1.0 / (1.0 + visits)

                    prob = tau * eta * penalty
                    probabilities.append((nxt, prob))
                    total_prob += prob

                if total_prob == 0:
                    break

                # Selección de la ruleta
                rand_val = random.uniform(0, total_prob)
                cumulative = 0
                selected_node = valid_neighbors[0]

                for nxt, prob in probabilities:
                    cumulative += prob
                    if rand_val <= cumulative:
                        selected_node = nxt
                        break

                # Mover hormiga
                current = selected_node
                path.append(current)
                visit_count[current] = visit_count.get(current, 0) + 1

            if reached_goal:
                path_length = len(path) - 1
                all_paths.append((path, path_length))
                if path_length < global_best_path_length:
                    global_best_path_length = path_length

        # Evaporación global de feromonas
        for node in pheromones:
            pheromones[node] *= (1.0 - evaporation)

        # Depósito de feromonas
        for path, path_length in all_paths:
            deposit = Q / path_length
            for node in path:
                if node in pheromones:
                    pheromones[node] += deposit

    return global_best_path_length

# ==========================================
# EXPERIMENTOS
# ==========================================
def run_experiments():
    print(f"{'Cuadricula':<12} | {'Total Nodos':<12} | {'Tiempo (s)':<12} | {'Pico RAM (MB)':<15} | {'Pasos Meta'}")
    print("-" * 75)

    # Nota: Los tamaños para ACO son más pequeños porque es computacionalmente más exigente
    sizes = [10, 20, 30, 50]

    for size in sizes:
        total_nodes = size * size

        # Usamos la misma función determinista que en A* y BFS
        obstacles = generate_deterministic_obstacles(size)

        tracemalloc.start()
        start_time = time.perf_counter()

        cost = aco_shortest_path(size, obstacles)

        end_time = time.perf_counter()
        current_ram, peak_ram = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        time_taken = end_time - start_time
        peak_ram_mb = peak_ram / (1024 * 1024)
        cost_str = str(cost) if cost != float('inf') else "Sin ruta"

        grid_str = f"{size}x{size}"
        print(f"{grid_str:<12} | {total_nodes:<12} | {time_taken:<12.5f} | {peak_ram_mb:<15.5f} | {cost_str}")

if __name__ == "__main__":
    run_experiments()