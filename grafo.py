import heapq
import time
import tracemalloc
import random
import numpy as np
import math
import matplotlib.pyplot as plt
import networkx as nx

# ==========================================
# GENERADOR DE GRAFOS DETERMINISTA
# ==========================================
def generate_fixed_graph(num_nodes, seed=42):
    random.seed(seed)
    np.random.seed(seed)
    # Coordenadas espaciales para heurística
    pos = {i: (random.uniform(0, 100), random.uniform(0, 100)) for i in range(num_nodes)}
    adj = {i: [] for i in range(num_nodes)}
    
    # Garantizar conectividad mínima (camino lineal 0-1-2...n)
    for i in range(num_nodes - 1):
        d = math.dist(pos[i], pos[i+1])
        w = round(d * random.uniform(1.0, 1.2), 2)
        adj[i].append((i+1, w))
        adj[i+1].append((i, w))
    
    # Añadir aristas aleatorias (densidad controlada)
    edges_to_add = int(num_nodes * 1.5)
    for _ in range(edges_to_add):
        u = random.randint(0, num_nodes - 1)
        v = random.randint(0, num_nodes - 1)
        if u != v:
            d = math.dist(pos[u], pos[v])
            w = round(d * random.uniform(1.0, 2.0), 2)
            adj[u].append((v, w))
            adj[v].append((u, w))
            
    return pos, adj

# ==========================================
# ALGORITMOS (A*, BFS BIDIR, ACO)
# ==========================================
def a_star(nodes, adj, start, goal):
    h = lambda n: math.dist(nodes[n], nodes[goal])
    pq = [(h(start), 0, start)]
    best_g = {start: 0}
    while pq:
        f, g, u = heapq.heappop(pq)
        if u == goal: return round(g, 2)
        if g > best_g.get(u, float('inf')): continue
        for v, w in adj[u]:
            if g + w < best_g.get(v, float('inf')):
                best_g[v] = g + w
                heapq.heappush(pq, (g + w + h(v), g + w, v))
    return float('inf')

def bfs_bidireccional(adj, start, goal):
    pf, pb = [(0, start)], [(0, goal)]
    df, db = {start: 0}, {goal: 0}
    vf, vb = set(), set()
    mu = float('inf')
    while pf and pb:
        if pf[0][0] <= pb[0][0]:
            d, u = heapq.heappop(pf)
            if u in vf: continue
            vf.add(u)
            for v, w in adj[u]:
                if df[u]+w < df.get(v, float('inf')):
                    df[v] = df[u]+w
                    heapq.heappush(pf, (df[v], v))
                    if v in db: mu = min(mu, df[v] + db[v])
        else:
            d, u = heapq.heappop(pb)
            if u in vb: continue
            vb.add(u)
            for v, w in adj[u]:
                if db[u]+w < db.get(v, float('inf')):
                    db[v] = db[u]+w
                    heapq.heappush(pb, (db[v], v))
                    if v in df: mu = min(mu, db[v] + df[v])
        if pf and pb and (pf[0][0] + pb[0][0]) >= mu: break
    return round(mu, 2)

def aco_graph(adj, start, goal, num_nodes):
    # Parámetros ajustados para mayor éxito en grafos grandes
    ants = 40
    iters = 15
    best_dist = float('inf')
    
    # Feromona inicial (en todas las aristas)
    pheromones = {}
    for u in adj:
        for v, w in adj[u]:
            pheromones[tuple(sorted((u, v)))] = 1.0

    for _ in range(iters):
        for _ in range(ants):
            curr = start
            d_acum = 0
            visited = {start} # LISTA TABÚ: Evita bucles infinitos
            path = [start]
            
            # Límite de pasos para evitar caminatas erráticas demasiado largas
            for _ in range(num_nodes * 3):
                if curr == goal: break
                
                opts = []
                for v, w in adj[curr]:
                    if v not in visited: # Validación de lista tabú
                        tau = pheromones[tuple(sorted((curr, v)))]
                        # Visibilidad: Combinamos cercanía local y rastro
                        eta = 1.0 / (w**2) 
                        opts.append((v, tau * eta, w))
                
                if not opts: break # Hormiga atrapada en callejón sin salida
                
                nodes_v, probs, weights = zip(*opts)
                p_array = np.array(probs)
                p_normalized = p_array / p_array.sum()
                
                # Selección estocástica
                next_node_idx = np.random.choice(len(nodes_v), p=p_normalized)
                curr = nodes_v[next_node_idx]
                d_acum += weights[next_node_idx]
                visited.add(curr)
                path.append(curr)
            
            if curr == goal:
                if d_acum < best_dist:
                    best_dist = d_acum
                    # Refuerzo de feromona: Solo los que llegan a la meta dejan rastro
                    for i in range(len(path)-1):
                        pheromones[tuple(sorted((path[i], path[i+1])))] += 1.0

    return round(best_dist, 2) if best_dist != float('inf') else "No convergió"

# ==========================================
# VISUALIZACIÓN Y EXPERIMENTOS
# ==========================================
def run_benchmark():
    sizes = [10, 50, 100, 200, 500]
    fig, axes = plt.subplots(1, 5, figsize=(20, 4))
    
    print(f"{'Algoritmo':<18} | {'Nodos':<6} | {'Tiempo(s)':<10} | {'RAM(MB)':<10} | {'Coste'}")
    print("-" * 65)

    for i, n in enumerate(sizes):
        pos, adj = generate_fixed_graph(n)
        
        # Dibujar grafo (NetworkX solo para visualización)
        G = nx.Graph()
        for u in adj:
            for v, w in adj[u]: G.add_edge(u, v)
        nx.draw(G, pos, ax=axes[i], node_size=10, node_color='teal', edge_color='gray', alpha=0.5)
        axes[i].set_title(f"Grafo n={n}")

        for name, func in [("A*", lambda: a_star(pos, adj, 0, n-1)),
                           ("BFS Bidireccional", lambda: bfs_bidireccional(adj, 0, n-1)),
                           ("ACO", lambda: aco_graph(adj, 0, n-1, n))]:
            tracemalloc.start()
            t0 = time.perf_counter()
            res = func()
            t1 = time.perf_counter()
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            print(f"{name:<18} | {n:<6} | {t1-t0:<10.4f} | {peak/1024**2:<10.4f} | {res}")
        print("-" * 65)
    
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    run_benchmark()