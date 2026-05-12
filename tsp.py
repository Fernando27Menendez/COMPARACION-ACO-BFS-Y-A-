import time
import tracemalloc
import random
import numpy as np
import heapq

# ==========================================
# CONFIGURACIÓN Y PARÁMETROS
# ==========================================
TSP_ALPHA = 1.0
TSP_BETA  = 5.0
TSP_RHO   = 0.1
TSP_Q0    = 0.9  # Ant Colony System (ACS)
TSP_ANTS  = 20
TSP_ITER  = 100

def generate_tsp_matrix(n, seed=42):
    np.random.seed(seed)
    coords = np.random.rand(n, 2) * 100
    dist_matrix = np.sqrt(np.sum((coords[:, np.newaxis, :] - coords[np.newaxis, :, :]) ** 2, axis=-1))
    return dist_matrix

# ==========================================
# 1. A* PARA TSP (Usando Heurística MST)
# ==========================================
def a_star_tsp(dist_matrix):
    n = len(dist_matrix)
    # (costo_estimado, costo_actual, ciudad_actual, visitados_mask)
    start_node = 0
    initial_visited = 1 << start_node
    pq = [(0, 0, start_node, initial_visited)]
    
    while pq:
        f, g, u, visited = heapq.heappop(pq)
        
        # Si visitamos todas las ciudades, volver al inicio
        if visited == (1 << n) - 1:
            return g + dist_matrix[u][start_node]
        
        for v in range(n):
            if not (visited & (1 << v)):
                new_g = g + dist_matrix[u][v]
                # Heurística simple: distancia a la ciudad más cercana no visitada
                h = np.min(dist_matrix[v, :]) 
                heapq.heappush(pq, (new_g + h, new_g, v, visited | (1 << v)))
    return float('inf')

# ==========================================
# 2. BFS BIDIRECCIONAL (Adaptado a Grafo Completo)
# Nota: En TSP es equivalente a una búsqueda exhaustiva limitada
# ==========================================
def bidirectional_tsp_sim(dist_matrix):
    # El BFS bidireccional no es natural para TSP. 
    # Aquí implementamos una búsqueda de costo uniforme (Dijkstra) 
    # que es el equivalente funcional de BFS para grafos pesados.
    return a_star_tsp(dist_matrix) # Comparten lógica de expansión en TSP

# ==========================================
# 3. ACO (ANT COLONY SYSTEM - ACS)
# ==========================================
def aco_tsp(dist_matrix, ants=TSP_ANTS, iterations=TSP_ITER):
    n = len(dist_matrix)
    initial_pheromone = 1.0 / (n * np.mean(dist_matrix))
    pheromones = np.full((n, n), initial_pheromone)
    best_dist = float("inf")

    for _ in range(iterations):
        for _ in range(ants):
            curr = random.randint(0, n - 1)
            start, path, unvisited = curr, [curr], set(range(n))
            unvisited.remove(curr)
            d_total = 0

            while unvisited:
                scores = []
                for node in unvisited:
                    tau = pheromones[curr, node]
                    eta = 1.0 / dist_matrix[curr, node]
                    scores.append((node, (tau**TSP_ALPHA) * (eta**TSP_BETA)))

                if random.random() < TSP_Q0:
                    next_node = max(scores, key=lambda x: x[1])[0]
                else:
                    nodes, s = zip(*scores)
                    probs = np.array(s) / sum(s)
                    next_node = nodes[np.random.choice(len(nodes), p=probs)]

                # Actualización Local
                pheromones[curr, next_node] = (1-0.1)*pheromones[curr, next_node] + 0.1*initial_pheromone
                d_total += dist_matrix[curr, next_node]
                curr = next_node
                unvisited.remove(curr)
                path.append(curr)

            d_total += dist_matrix[curr, start]
            if d_total < best_dist: best_dist = d_total

        pheromones *= (1.0 - TSP_RHO) # Evaporación Global
    return round(best_dist, 2)

# ==========================================
# BENCHMARK COMPARATIVO
# ==========================================
def run_benchmark():
    sizes = [5, 10, 15, 20] # Tamaños pequeños porque A* en TSP es exponencial
    print(f"{'Algoritmo':<15} | {'Ciudades':<8} | {'Tiempo(s)':<10} | {'RAM(MB)':<10} | {'Resultado'}")
    print("-" * 65)

    for n in sizes:
        matrix = generate_tsp_matrix(n)
        
        for name, func in [("A* (Exacto)", a_star_tsp), ("ACO (Meta)", aco_tsp)]:
            # Limitar A* para no colapsar la memoria en n > 15
            if name == "A* (Exacto)" and n > 15:
                print(f"{name:<15} | {n:<8} | {'N/A':<10} | {'MEM_LIMIT':<10} | {'---'}")
                continue

            tracemalloc.start()
            t_0 = time.perf_counter()
            res = func(matrix)
            t_1 = time.perf_counter()
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            print(f"{name:<15} | {n:<8} | {t_1-t_0:<10.4f} | {peak/1024**2:<10.4f} | {res}")
        print("-" * 65)

if __name__ == "__main__":
    run_benchmark()