#include <iostream>
#include <vector>
#include <queue>
#include <chrono>
#include <cmath>
#include <iomanip>
#include <random>
#include <algorithm>
#include <climits>
#include <windows.h>
#include <psapi.h>

using namespace std;

const int dx[] = {0, 0, -1, 1};
const int dy[] = {-1, 1, 0, 0};

double getPeakRSS() {
    PROCESS_MEMORY_COUNTERS pmc;
    if (GetProcessMemoryInfo(GetCurrentProcess(), &pmc, sizeof(pmc))) {
        return (double)pmc.PeakWorkingSetSize / (1024.0 * 1024.0);
    }
    return 0.0;
}

// Generador idéntico a tus .py con zona segura 2x2
vector<vector<bool>> generarMapa(int N, double densidad = 0.2) {
    vector<vector<bool>> obs(N, vector<bool>(N, false));
    mt19937 rng(42); 
    uniform_real_distribution<double> dist(0.0, 1.0);
    auto es_segura = [&](int x, int y) {
        if ((x <= 1 && y <= 1) || (x >= N-2 && y >= N-2)) return true;
        return false;
    };
    for (int y = 0; y < N; ++y) {
        for (int x = 0; x < N; ++x) {
            if (es_segura(x, y)) continue;
            if (dist(rng) < densidad) obs[y][x] = true;
        }
    }
    return obs;
}

// --- A* ---
int a_star(int N, const vector<vector<bool>>& obs) {
    priority_queue<pair<int, pair<int, int>>, vector<pair<int, pair<int, int>>>, greater<pair<int, pair<int, int>>>> pq;
    vector<vector<int>> g(N, vector<int>(N, INT_MAX));
    g[0][0] = 0;
    pq.push({abs(N-1) + abs(N-1), {0, 0}});
    while (!pq.empty()) {
        auto [f, pos] = pq.top(); pq.pop();
        int x = pos.first, y = pos.second;
        if (x == N - 1 && y == N - 1) return g[y][x];
        for (int i = 0; i < 4; i++) {
            int nx = x + dx[i], ny = y + dy[i];
            if (nx >= 0 && nx < N && ny >= 0 && ny < N && !obs[ny][nx]) {
                if (g[y][x] + 1 < g[ny][nx]) {
                    g[ny][nx] = g[y][x] + 1;
                    pq.push({g[ny][nx] + abs(nx-(N-1)) + abs(ny-(N-1)), {nx, ny}});
                }
            }
        }
    }
    return -1;
}

// --- BFS Bidireccional ---
int bfs_bidirectional(int N, const vector<vector<bool>>& obs) {
    vector<vector<int>> d_s(N, vector<int>(N, -1)), d_g(N, vector<int>(N, -1));
    queue<pair<int, int>> q_s, q_g;
    d_s[0][0] = 0; d_g[N-1][N-1] = 0;
    q_s.push({0, 0}); q_g.push({N-1, N-1});
    while (!q_s.empty() && !q_g.empty()) {
        int sz_s = q_s.size();
        while(sz_s--) {
            auto [x, y] = q_s.front(); q_s.pop();
            for(int i=0; i<4; i++){
                int nx=x+dx[i], ny=y+dy[i];
                if(nx>=0 && nx<N && ny>=0 && ny<N && !obs[ny][nx] && d_s[ny][nx] == -1){
                    d_s[ny][nx] = d_s[y][x] + 1;
                    if(d_g[ny][nx] != -1) return d_s[ny][nx] + d_g[ny][nx];
                    q_s.push({nx, ny});
                }
            }
        }
        int sz_g = q_g.size();
        while(sz_g--){
            auto [x, y] = q_g.front(); q_g.pop();
            for(int i=0; i<4; i++){
                int nx=x+dx[i], ny=y+dy[i];
                if(nx>=0 && nx<N && ny>=0 && ny<N && !obs[ny][nx] && d_g[ny][nx] == -1){
                    d_g[ny][nx] = d_g[y][x] + 1;
                    if(d_s[ny][nx] != -1) return d_s[ny][nx] + d_g[ny][nx];
                    q_g.push({nx, ny});
                }
            }
        }
    }
    return -1;
}

// --- ACO CONVERGENTE (FORZADO) ---
int aco(int N, const vector<vector<bool>>& obs) {
    int num_ants = 40;
    double alpha = 1.0, beta = 3.0, rho = 0.1; // Beta alto ayuda a guiar hacia la meta
    vector<vector<vector<double>>> ph(N, vector<vector<double>>(N, vector<double>(4, 1.0)));
    mt19937 gen(42);
    int best_cost = INT_MAX;

    // Bucle hasta que se encuentre al menos una ruta válida
    while (best_cost == INT_MAX) {
        vector<pair<vector<int>, int>> successful_paths;
        for (int a = 0; a < num_ants; a++) {
            int x = 0, y = 0, steps = 0;
            vector<int> path_dirs;
            vector<vector<bool>> visited(N, vector<bool>(N, false));
            visited[0][0] = true;

            // Aumento del límite de pasos para que no se rinda
            while (steps < N * N * 10) { 
                if (x == N - 1 && y == N - 1) break;
                vector<double> probs; vector<int> moves; double total = 0;
                for (int i = 0; i < 4; i++) {
                    int nx = x + dx[i], ny = y + dy[i];
                    if (nx >= 0 && nx < N && ny >= 0 && ny < N && !obs[ny][nx] && !visited[ny][nx]) {
                        double eta = 1.0 / (abs(nx-(N-1)) + abs(ny-(N-1)) + 1.0);
                        double p = pow(ph[y][x][i], alpha) * pow(eta, beta);
                        probs.push_back(p); moves.push_back(i); total += p;
                    }
                }
                if (total == 0) break; // Callejón sin salida
                uniform_real_distribution<> dis(0, total);
                double r = dis(gen), s = 0;
                int chosen = moves[0];
                for (size_t i = 0; i < probs.size(); i++) {
                    s += probs[i]; if (r <= s) { chosen = moves[i]; break; }
                }
                path_dirs.push_back(chosen);
                x += dx[chosen]; y += dy[chosen]; visited[y][x] = true; steps++;
            }
            if (x == N - 1 && y == N - 1) {
                successful_paths.push_back({path_dirs, steps});
                if (steps < best_cost) best_cost = steps;
            }
        }
        // Actualizar feromonas
        for(int i=0; i<N; i++) for(int j=0; j<N; j++) for(int k=0; k<4; k++) ph[i][j][k] *= (1.0 - rho);
        for (auto& p : successful_paths) {
            double q = 100.0 / p.second;
            int cx = 0, cy = 0;
            for (int dir : p.first) {
                ph[cy][cx][dir] += q;
                cx += dx[dir]; cy += dy[dir];
            }
        }
    }
    return best_cost;
}

int main() {
    vector<int> sizes = {10, 50, 100};
    cout << left << setw(12) << "Alg" << setw(10) << "Grid" << setw(15) << "ms" << setw(15) << "MB" << "Pasos" << endl;
    cout << string(65, '-') << endl;
    for (int N : sizes) {
        auto mapa = generarMapa(N);
        // A*
        double m1 = getPeakRSS(); auto s1 = chrono::high_resolution_clock::now();
        int c1 = a_star(N, mapa); auto e1 = chrono::high_resolution_clock::now();
        cout << setw(12) << "A*" << setw(10) << N << setw(15) << chrono::duration<double, milli>(e1-s1).count() << setw(15) << max(0.0, getPeakRSS()-m1) << c1 << endl;
        // BFS
        double m2 = getPeakRSS(); auto s2 = chrono::high_resolution_clock::now();
        int c2 = bfs_bidirectional(N, mapa); auto e2 = chrono::high_resolution_clock::now();
        cout << setw(12) << "BFS Bidir" << setw(10) << N << setw(15) << chrono::duration<double, milli>(e2-s2).count() << setw(15) << max(0.0, getPeakRSS()-m2) << c2 << endl;
        // ACO
        double m3 = getPeakRSS(); auto s3 = chrono::high_resolution_clock::now();
        int c3 = aco(N, mapa); auto e3 = chrono::high_resolution_clock::now();
        cout << setw(12) << "ACO" << setw(10) << N << setw(15) << chrono::duration<double, milli>(e3-s3).count() << setw(15) << max(0.0, getPeakRSS()-m3) << c3 << endl;
        cout << string(65, '-') << endl;
    }
    return 0;
}