import pygame
import math
import heapq
import random
import sys
import time
import tracemalloc
from collections import deque

# --- CONFIGURACIÓN BASE ---
GRID_WIDTH = 600  # Área fija para el mapa
UI_WIDTH = 350    # Panel derecho más ancho para los botones
WINDOW_WIDTH = GRID_WIDTH + UI_WIDTH
WINDOW_HEIGHT = 600

pygame.init()
WIN = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Visualizador Interactivo: A*, BFS y ACO")
FONT = pygame.font.SysFont("consolas", 14)
FONT_BOLD = pygame.font.SysFont("consolas", 16, bold=True)
FONT_BTN = pygame.font.SysFont("consolas", 14, bold=True)

# Paleta de Colores
WHITE = (245, 245, 245)
BLACK = (30, 30, 30)
RED = (231, 76, 60)
GREEN = (46, 204, 113)
BLUE = (52, 152, 219)
ORANGE = (230, 126, 34)
PURPLE = (155, 89, 182)
TURQUOISE = (64, 224, 208)
GREY = (200, 200, 200)
UI_BG = (44, 62, 80)
TEXT_COLOR = (236, 240, 241)
ACCENT_COLOR = (241, 196, 15)
BTN_BG = (52, 73, 94)
BTN_HOVER = (65, 91, 118)

# Métricas globales
stats = {
    "name": "-",
    "time": 0.0,
    "ram": 0.0,
    "steps": 0,
    "status": "Esperando...",
    "grid_size": 25 # Tamaño por defecto
}

class Spot:
    def __init__(self, row, col, width, total_rows):
        self.row, self.col = row, col
        self.x, self.y = row * width, col * width
        self.color = WHITE
        self.neighbors = []
        self.width = width
        self.total_rows = total_rows

    def get_pos(self): return self.row, self.col
    def is_barrier(self): return self.color == BLACK
    def reset(self): self.color = WHITE
    def make_start(self): self.color = ORANGE
    def make_barrier(self): self.color = BLACK
    def make_end(self): self.color = BLUE
    def make_closed(self): self.color = RED
    def make_open(self): self.color = GREEN
    def make_closed_alt(self): self.color = TURQUOISE
    def make_open_alt(self): self.color = (173, 216, 230)
    def make_path(self): self.color = PURPLE

    def draw(self, win):
        pygame.draw.rect(win, self.color, (self.x, self.y, self.width, self.width))

    def update_neighbors(self, grid):
        self.neighbors = []
        directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        for dr, dc in directions:
            r, c = self.row + dr, self.col + dc
            if 0 <= r < self.total_rows and 0 <= c < self.total_rows:
                if not grid[r][c].is_barrier():
                    self.neighbors.append(grid[r][c])

class Button:
    def __init__(self, x, y, width, height, text, action=None, param=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action = action
        self.param = param
        self.color = BTN_BG

    def draw(self, win):
        pos = pygame.mouse.get_pos()
        if self.rect.collidepoint(pos):
            pygame.draw.rect(win, BTN_HOVER, self.rect, border_radius=5)
        else:
            pygame.draw.rect(win, self.color, self.rect, border_radius=5)
            
        pygame.draw.rect(win, ACCENT_COLOR, self.rect, width=1, border_radius=5)
        text_surf = FONT_BTN.render(self.text, True, TEXT_COLOR)
        text_rect = text_surf.get_rect(center=self.rect.center)
        win.blit(text_surf, text_rect)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                if self.action:
                    if self.param is not None:
                        self.action(self.param)
                    else:
                        self.action()

# --- FUNCIONES DE CREACIÓN DE MAPA ---
def make_grid(rows, width):
    grid = []
    gap = width // rows
    for i in range(rows):
        grid.append([])
        for j in range(rows):
            spot = Spot(i, j, gap, rows)
            grid[i].append(spot)
    return grid

def draw_grid_lines(win, rows, width):
    gap = width // rows
    for i in range(rows):
        pygame.draw.line(win, GREY, (0, i * gap), (width, i * gap))
        for j in range(rows):
            pygame.draw.line(win, GREY, (j * gap, 0), (j * gap, width))

def draw_ui(win, buttons):
    pygame.draw.rect(win, UI_BG, (GRID_WIDTH, 0, UI_WIDTH, WINDOW_HEIGHT))
    
    # 1. Panel de Métricas
    y_offset = 20
    win.blit(FONT_BOLD.render("MÉTRICAS EN TIEMPO REAL", True, ACCENT_COLOR), (GRID_WIDTH + 20, y_offset))
    y_offset += 40
    
    labels = [
        f"Algoritmo: {stats['name']}",
        f"Nodos Totales: {stats['grid_size']}x{stats['grid_size']} ({stats['grid_size']**2})",
        f"Estado: {stats['status']}",
        f"Tiempo: {stats['time']:.5f} s",
        f"Pico RAM: {stats['ram']:.4f} MB",
        f"Costo (Pasos): {stats['steps']}"
    ]
    
    for label in labels:
        win.blit(FONT.render(label, True, TEXT_COLOR), (GRID_WIDTH + 20, y_offset))
        y_offset += 30

    # 2. Secciones de Botones
    win.blit(FONT_BOLD.render("1. TAMAÑO DE CUADRÍCULA", True, ACCENT_COLOR), (GRID_WIDTH + 20, 240))
    win.blit(FONT_BOLD.render("2. ALGORITMOS DE BÚSQUEDA", True, ACCENT_COLOR), (GRID_WIDTH + 20, 320))
    win.blit(FONT_BOLD.render("3. ACCIONES Y LIMPIEZA", True, ACCENT_COLOR), (GRID_WIDTH + 20, 470))
    
    # Dibujar Botones
    for btn in buttons:
        btn.draw(win)

def draw(win, grid, rows, width, buttons):
    for row in grid:
        for spot in row:
            spot.draw(win)
    draw_grid_lines(win, rows, width)
    draw_ui(win, buttons)
    pygame.display.update()

def clear_path(grid, start, end):
    for row in grid:
        for spot in row:
            if spot != start and spot != end and not spot.is_barrier():
                spot.reset()

def heuristic(p1, p2):
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])

# ==========================================
# ALGORITMOS
# ==========================================
def reconstruct_path(came_from, current, draw_func):
    pasos = 0
    while current in came_from:
        current = came_from[current]
        current.make_path()
        pasos += 1
        draw_func()
    return pasos


def algorithm_astar(draw_func, grid, start, end):
    stats["name"] = "A* (A-Estrella)"
    stats["status"] = "Calculando..."
    draw_func()

    tracemalloc.start()
    
    # NUEVO: Variable para acumular solo el tiempo de lógica
    total_calc_time = 0.0 
    loop_count = 0 # Para controlar cada cuántos pasos dibujamos

    count = 0
    open_set = []
    heapq.heappush(open_set, (0, count, start))
    came_from = {}
    g_score = {spot: float("inf") for row in grid for spot in row}
    g_score[start] = 0
    f_score = {spot: float("inf") for row in grid for spot in row}
    f_score[start] = heuristic(start.get_pos(), end.get_pos())
    open_set_hash = {start}

    while open_set:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()

        # INICIA CRONÓMETRO DE LÓGICA
        step_start_time = time.perf_counter()

        current = heapq.heappop(open_set)[2]
        open_set_hash.remove(current)

        if current == end:
            # Sumar el último paso antes de terminar
            total_calc_time += (time.perf_counter() - step_start_time)
            
            _, peak_ram = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            stats["time"] = total_calc_time # Usamos el tiempo acumulado puro
            stats["ram"] = peak_ram / (1024 * 1024)
            stats["status"] = "Completado"
            stats["steps"] = reconstruct_path(came_from, end, draw_func)
            start.make_start()
            end.make_end()
            return True

        for neighbor in current.neighbors:
            temp_g_score = g_score[current] + 1
            if temp_g_score < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = temp_g_score
                f_score[neighbor] = temp_g_score + heuristic(neighbor.get_pos(), end.get_pos())
                if neighbor not in open_set_hash:
                    count += 1
                    heapq.heappush(open_set, (f_score[neighbor], count, neighbor))
                    open_set_hash.add(neighbor)
                    if neighbor != end: neighbor.make_open()

        if current != start: current.make_closed()

        # PAUSA EL CRONÓMETRO ANTES DE DIBUJAR
        total_calc_time += (time.perf_counter() - step_start_time)

        # Renderizado optimizado: dibuja 1 de cada 5 cuadros
        loop_count += 1
        if loop_count % 5 == 0: 
            draw_func()
            
    stats["status"] = "Sin Ruta"
    tracemalloc.stop()
    return False

def reconstruct_bidirectional(visited_start, visited_end, meeting_point, draw_func):
    pasos = 0
    curr = meeting_point
    while curr in visited_start and visited_start[curr] is not None:
        curr.make_path()
        curr = visited_start[curr]
        pasos += 1
        draw_func()
    curr = meeting_point
    while curr in visited_end and visited_end[curr] is not None:
        curr.make_path()
        curr = visited_end[curr]
        pasos += 1
        draw_func()
    return pasos

def algorithm_bfs(draw_func, grid, start, end):
    stats["name"] = "BFS Bidireccional"
    stats["status"] = "Calculando..."
    draw_func()

    tracemalloc.start()
    start_time = time.perf_counter()

    queue_start = deque([start])
    queue_end = deque([end])
    visited_start = {start: None}
    visited_end = {end: None}

    while queue_start and queue_end:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()

        current_s = queue_start.popleft()
        for neighbor in current_s.neighbors:
            if neighbor not in visited_start:
                visited_start[neighbor] = current_s
                queue_start.append(neighbor)
                if neighbor != end: neighbor.make_open()
                
                if neighbor in visited_end:
                    end_time = time.perf_counter()
                    _, peak_ram = tracemalloc.get_traced_memory()
                    tracemalloc.stop()
                    stats["time"] = end_time - start_time
                    stats["ram"] = peak_ram / (1024 * 1024)
                    stats["status"] = "Completado"
                    stats["steps"] = reconstruct_bidirectional(visited_start, visited_end, neighbor, draw_func)
                    start.make_start()
                    end.make_end()
                    return True
        if current_s != start and current_s != end: current_s.make_closed()

        current_e = queue_end.popleft()
        for neighbor in current_e.neighbors:
            if neighbor not in visited_end:
                visited_end[neighbor] = current_e
                queue_end.append(neighbor)
                if neighbor != start: neighbor.make_open_alt()
                
                if neighbor in visited_start:
                    end_time = time.perf_counter()
                    _, peak_ram = tracemalloc.get_traced_memory()
                    tracemalloc.stop()
                    stats["time"] = end_time - start_time
                    stats["ram"] = peak_ram / (1024 * 1024)
                    stats["status"] = "Completado"
                    stats["steps"] = reconstruct_bidirectional(visited_start, visited_end, neighbor, draw_func)
                    start.make_start()
                    end.make_end()
                    return True
        if current_e != start and current_e != end: current_e.make_closed_alt()
        draw_func()
    
    stats["status"] = "Sin Ruta"
    tracemalloc.stop()
    return False

def algorithm_aco(draw_func, grid, start, end, grid_size):
    stats["name"] = "ACO (Hormigas)"
    stats["status"] = "Calculando..."
    draw_func()

    tracemalloc.start()
    start_time = time.perf_counter()

    alpha = 1.0
    beta = 2.0
    evaporation = 0.5
    Q = 100
    num_ants = 30
    iterations = 30
    max_steps = grid_size * grid_size * 2

    pheromones = {spot: 1.0 for row in grid for spot in row if not spot.is_barrier()}
    global_best_path = []
    global_best_len = float('inf')

    for it in range(iterations):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
        
        all_paths = []
        for _ in range(num_ants):
            current = start
            path = [current]
            visit_count = {current: 1}
            reached_goal = False

            for _ in range(max_steps):
                if current == end:
                    reached_goal = True
                    break
                
                valid_neighbors = [n for n in current.neighbors if visit_count.get(n, 0) < 3]
                if not valid_neighbors: break

                probs = []
                total_prob = 0
                for n in valid_neighbors:
                    tau = pheromones.get(n, 1.0) ** alpha
                    dist = heuristic(n.get_pos(), end.get_pos())
                    eta = (1.0 / dist if dist > 0 else 10.0) ** beta
                    penalty = 1.0 / (1.0 + visit_count.get(n, 0))
                    prob = tau * eta * penalty
                    probs.append((n, prob))
                    total_prob += prob

                if total_prob == 0: break
                
                rand_val = random.uniform(0, total_prob)
                cum = 0
                selected = valid_neighbors[0]
                for n, p in probs:
                    cum += p
                    if rand_val <= cum:
                        selected = n
                        break
                
                current = selected
                path.append(current)
                visit_count[current] = visit_count.get(current, 0) + 1
            
            if reached_goal:
                all_paths.append((path, len(path)-1))
                if len(path)-1 < global_best_len:
                    global_best_len = len(path)-1
                    global_best_path = path
        
        for node in pheromones:
            pheromones[node] *= (1.0 - evaporation)
        for path, path_len in all_paths:
            deposit = Q / path_len
            for node in path:
                if node in pheromones: pheromones[node] += deposit
        
        max_phero = max(pheromones.values()) if pheromones else 1.0
        for row in grid:
            for spot in row:
                if not spot.is_barrier() and spot != start and spot != end:
                    intensity = min(1.0, pheromones.get(spot, 1.0) / max_phero)
                    r, g, b = 255, max(0, int(255 - (150 * intensity))), max(0, int(255 - (255 * intensity)))
                    spot.color = (r, g, b)
        
        for node in global_best_path:
            if node != start and node != end: node.make_path()
        draw_func()

    end_time = time.perf_counter()
    _, peak_ram = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    if global_best_len != float('inf'):
        stats["time"] = end_time - start_time
        stats["ram"] = peak_ram / (1024 * 1024)
        stats["status"] = "Completado"
        stats["steps"] = global_best_len
    else:
        stats["status"] = "Sin Ruta"

    start.make_start()
    end.make_end()

# ==========================================
# GESTIÓN GLOBAL Y EVENTOS
# ==========================================
def main():
    grid = make_grid(stats["grid_size"], GRID_WIDTH)
    start = grid[0][0]
    start.make_start()
    end = grid[stats["grid_size"] - 1][stats["grid_size"] - 1]
    end.make_end()

    # --- Acciones de Botones ---
    def btn_set_size(size):
        nonlocal grid, start, end
        stats["grid_size"] = size
        stats["name"] = "-"
        stats["status"] = f"Mapa {size}x{size} Creado"
        stats["time"] = 0.0
        stats["ram"] = 0.0
        stats["steps"] = 0
        grid = make_grid(size, GRID_WIDTH)
        start = grid[0][0]
        end = grid[size - 1][size - 1]
        start.make_start()
        end.make_end()

    def btn_run_astar():
        for row in grid:
            for spot in row: spot.update_neighbors(grid)
        clear_path(grid, start, end)
        algorithm_astar(lambda: draw(WIN, grid, stats["grid_size"], GRID_WIDTH, buttons), grid, start, end)

    def btn_run_bfs():
        for row in grid:
            for spot in row: spot.update_neighbors(grid)
        clear_path(grid, start, end)
        algorithm_bfs(lambda: draw(WIN, grid, stats["grid_size"], GRID_WIDTH, buttons), grid, start, end)

    def btn_run_aco():
        for row in grid:
            for spot in row: spot.update_neighbors(grid)
        clear_path(grid, start, end)
        algorithm_aco(lambda: draw(WIN, grid, stats["grid_size"], GRID_WIDTH, buttons), grid, start, end, stats["grid_size"])

    def btn_clear():
        clear_path(grid, start, end)
        stats["status"] = "Rutas Limpiadas"

    def btn_reset():
        nonlocal start, end
        for row in grid:
            for spot in row: spot.reset()
        start.make_start()
        end.make_end()
        stats["status"] = "Mapa Reiniciado"
        stats["name"] = "-"
        stats["time"] = 0.0
        stats["ram"] = 0.0
        stats["steps"] = 0

    # Creación de Botones
    buttons = [
        # Tamaños
        Button(GRID_WIDTH + 20, 270, 90, 30, "10 x 10", action=btn_set_size, param=10),
        Button(GRID_WIDTH + 120, 270, 90, 30, "25 x 25", action=btn_set_size, param=25),
        Button(GRID_WIDTH + 220, 270, 90, 30, "50 x 50", action=btn_set_size, param=50),
        # Algoritmos
        Button(GRID_WIDTH + 20, 350, 300, 35, "Ejecutar A* (A-Estrella)", action=btn_run_astar),
        Button(GRID_WIDTH + 20, 395, 300, 35, "Ejecutar BFS Bidireccional", action=btn_run_bfs),
        Button(GRID_WIDTH + 20, 440, 300, 35, "Ejecutar ACO (Hormigas)", action=btn_run_aco),
        # Limpieza
        Button(GRID_WIDTH + 20, 500, 140, 35, "Limpiar Rutas", action=btn_clear),
        Button(GRID_WIDTH + 180, 500, 140, 35, "Borrar Todo", action=btn_reset)
    ]

    run = True
    while run:
        draw(WIN, grid, stats["grid_size"], GRID_WIDTH, buttons)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False

            # Gestionar clics en los botones
            for btn in buttons:
                btn.handle_event(event)

            # Dibujar obstáculos (Clic izquierdo en el mapa)
            if pygame.mouse.get_pressed()[0]: 
                pos = pygame.mouse.get_pos()
                if pos[0] < GRID_WIDTH:
                    gap = GRID_WIDTH // stats["grid_size"]
                    row, col = pos[0] // gap, pos[1] // gap
                    spot = grid[row][col]
                    if spot != start and spot != end:
                        spot.make_barrier()

            # Borrar obstáculos (Clic derecho en el mapa)
            elif pygame.mouse.get_pressed()[2]: 
                pos = pygame.mouse.get_pos()
                if pos[0] < GRID_WIDTH:
                    gap = GRID_WIDTH // stats["grid_size"]
                    row, col = pos[0] // gap, pos[1] // gap
                    spot = grid[row][col]
                    if spot != start and spot != end:
                        spot.reset()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()