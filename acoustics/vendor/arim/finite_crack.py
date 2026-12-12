"""Finite 2D elastic crack Galerkin kernel adapted from arim.
Copyright (c) 2016-2025 arim contributors. MIT; see LICENSE.txt.
Source: ndtatbristol/arim commit 0cee9de26ae995ca80e00bc67801ffb3b1188e44,
src/arim/_scat_crack.py. Original Bristol code: A. Velichko/P. D. Wilcox;
Python implementation: Nicolas Budyn (as attributed in arim.scat).
Adaptations: no Numba dependency; SciPy complex quadrature via Python callables.
Retains native polarization/phase conventions; replaces cancellation-prone small-k
basis expressions by their convergent spherical-Bessel series.
Not yet normalized/coupled to the 3D nozzle operator signal.
"""
import numpy as np
import scipy.integrate as si
from numpy import cos,exp,pi,sin,sqrt

def _basis_series(k):
    term=1.+0j if isinstance(k,complex) else 1.
    result=term
    for m in range(1,18):
        term *= -k*k/(2*m*(2*m+7))
        result += term
    return result

def basis_function(k):
    if abs(k)<=1.:return _basis_series(k)
    return 105./k**7*(k*(k*k-15)*cos(k)-(6*k*k-15)*sin(k))


def sigma(k, k0):
    return sqrt(complex(k * k - k0 * k0)).conjugate()

def F(xi, xi2, h, beta):
    k = xi2 * h * beta
    F = basis_function(k)
    sigma_1 = sigma(beta, xi)
    sigma_2 = sigma(beta, 1)
    L2 = -(beta ** 2 - 0.5) ** 2 + beta ** 2 * sigma_1 * sigma_2
    return F ** 2 * L2

def P(k):
    if abs(k)<=1.:
        return exp(2j*k)*_basis_series(k)**2
    sk=(exp(2j*k)-1)/2j
    ck=(exp(2j*k)+1)/2
    value=105./k**7*(k*(k*k-15)*ck-(6*k*k-15)*sk)
    return value**2


def A_x_F1(x, xi, xi2, h_nodes, z):
    return F(xi, xi2, h_nodes, 1 - x ** 2) / sqrt(2 - x ** 2) * cos((1 - x ** 2) * z)

def A_x_F2(x, xi, xi2, h_nodes, z):
    return F(xi, xi2, h_nodes, 1 + x ** 2) / sqrt(2 + x ** 2) * cos((1 + x ** 2) * z)

def A_x_F(x, xi, xi2, h_nodes, z):
    return (-((1 + 1j * x ** 2) ** 2 - 0.5) ** 2 * P(xi2 * h_nodes * (1 + 1j * x ** 2)) / sqrt(2 + 1j * x ** 2) * exp(-1j * pi / 4) * exp(1j * (z - 2 * xi2 * h_nodes)) + (xi + 1j * x ** 2) ** 2 * P(xi2 * h_nodes * (xi + 1j * x ** 2)) * sqrt(2 * xi + 1j * x ** 2) * x ** 2 * exp(1j * pi / 4) * exp(1j * xi * (z - 2 * xi2 * h_nodes))) * exp(-(z - 2 * xi2 * h_nodes) * x ** 2)

def A_z_F1(x, xi, xi2, h_nodes, z):
    return F(xi, xi2, h_nodes, xi - x ** 2) / sqrt(2 * xi - x ** 2) * cos((xi - x ** 2) * z)

def A_z_F2(x, xi, xi2, h_nodes, z):
    return F(xi, xi2, h_nodes, xi + x ** 2) / sqrt(2 * xi + x ** 2) * cos((xi + x ** 2) * z)

def A_z_F(x, xi, xi2, h_nodes, z):
    return (-((xi + 1j * x ** 2) ** 2 - 0.5) ** 2 * P(xi2 * h_nodes * (xi + 1j * x ** 2)) / sqrt(2 * xi + 1j * x ** 2) * exp(-1j * pi / 4) * exp(xi * 1j * (z - 2 * xi2 * h_nodes)) + (1 + 1j * x ** 2) ** 2 * P(xi2 * h_nodes * (1 + 1j * x ** 2)) * sqrt(2 + 1j * x ** 2) * x ** 2 * exp(1j * pi / 4) * exp(1j * (z - 2 * xi2 * h_nodes))) * exp(-(z - 2 * xi2 * h_nodes) * x ** 2)

def crack_2d_scat_kernel(phi_in, phi_out_array, vel_L, vel_T, density, frequency, use_incident_L, use_incident_T, x_nodes, h_nodes, A_x, A_z, S_LL, S_LT, S_TL, S_TT):
    """
    work on one incident angle in order to cache the results of two to four
    linear solve
    """
    lame_lambda = density * (vel_L ** 2 - 2 * vel_T ** 2)
    lame_mu = density * vel_T ** 2
    omega = 2 * pi * frequency
    xi1 = 2 * pi * frequency / vel_L
    xi2 = 2 * pi * frequency / vel_T
    lambda_L = vel_L / frequency
    lambda_T = vel_T / frequency
    xi = vel_T / vel_L
    k_L = xi1
    k_T = xi2
    a_L = -1j * k_L * pi / xi2 ** 2
    a_T = -1j * k_T * pi / xi2 ** 2
    nv = np.array([0.0, 1.0], np.complex128)
    sv = np.array([-sin(phi_in), -cos(phi_in)], np.complex128)
    tv = np.array([sv[1], -sv[0]], np.complex128)
    if use_incident_L:
        b_L = exp(1j * k_L * x_nodes * sv[0]) * basis_function(-k_L * h_nodes * sv[0])
        b_x = -2 * sv[0] * sv[1] * b_L
        b_z = -(1 / xi ** 2 - 2 * sv[0] ** 2) * b_L
        vxL = np.linalg.solve(A_x, b_x)
        vzL = np.linalg.solve(A_z, b_z)
    if use_incident_T:
        b_T = exp(1j * k_T * x_nodes * sv[0]) * basis_function(-k_T * h_nodes * sv[0])
        b_x = -(tv[0] * sv[1] + tv[1] * sv[0]) * b_T
        b_z = -2 * tv[1] * sv[1] * b_T
        vxT = np.linalg.solve(A_x, b_x)
        vzT = np.linalg.solve(A_z, b_z)
    for j, phi_out in enumerate(phi_out_array):
        ev = np.array([sin(phi_out), cos(phi_out)], np.complex128)
        tv = np.array([ev[1], -ev[0]], np.complex128)
        c_L = basis_function(xi1 * h_nodes * ev[0]) * exp(-1j * xi1 * ev[0] * x_nodes)
        c_T = basis_function(xi2 * h_nodes * ev[0]) * exp(-1j * xi2 * ev[0] * x_nodes)
        if use_incident_L:
            v_L = np.array([a_L * np.dot(vxL, c_L), a_L * np.dot(vzL, c_L)])
            v_T = np.array([a_L * np.dot(vxL, c_T), a_L * np.dot(vzL, c_T)])
            S_LL[j] = 1 / 4 * sqrt(2 / pi) * exp(-1j * pi / 4) * xi1 ** (5 / 2) * (lame_lambda / (density * omega ** 2) * np.dot(v_L, nv) + 2 * lame_mu / (density * omega ** 2) * np.dot(v_L, ev) * np.dot(ev, nv)) / sqrt(lambda_L)
            S_LT[j] = 1 / 4 * sqrt(2 / pi) * exp(-1j * pi / 4) * xi2 ** (5 / 2) * lame_mu / (density * omega ** 2) * (np.dot(v_T, tv) * np.dot(ev, nv) + np.dot(v_T, ev) * np.dot(tv, nv)) / sqrt(lambda_T)
        if use_incident_T:
            v_L = np.array([a_T * np.dot(vxT, c_L), a_T * np.dot(vzT, c_L)])
            v_T = np.array([a_T * np.dot(vxT, c_T), a_T * np.dot(vzT, c_T)])
            S_TL[j] = -(1 / 4 * sqrt(2 / pi) * exp(-1j * pi / 4) * xi1 ** (5 / 2) * (lame_lambda / (density * omega ** 2) * np.dot(v_L, nv) + 2 * lame_mu / (density * omega ** 2) * np.dot(v_L, ev) * np.dot(ev, nv)) / sqrt(lambda_L))
            S_TT[j] = -(1 / 4 * sqrt(2 / pi) * exp(-1j * pi / 4) * xi2 ** (5 / 2) * lame_mu / (density * omega ** 2) * (np.dot(v_T, tv) * np.dot(ev, nv) + np.dot(v_T, ev) * np.dot(tv, nv)) / sqrt(lambda_T))
    return (S_LL, S_LT, S_TL, S_TT)
def _matrix(kind,xi,xi2,h_nodes,num_nodes):
    z_values=xi2*h_nodes*np.arange(num_nodes)
    coefficients=np.zeros(num_nodes,complex)
    first=A_x_F1 if kind=='x' else A_z_F1
    second=A_x_F2 if kind=='x' else A_z_F2
    general=A_x_F if kind=='x' else A_z_F
    def integrate(fun,upper,z):
        def value(x):return fun(x,xi,xi2,h_nodes,z)
        return si.quad(lambda x:value(x).real,0,upper,limit=200)[0]+1j*si.quad(lambda x:value(x).imag,0,upper,limit=200)[0]
    for i,z in enumerate(z_values):
        if i<2:
            coefficients[i]=4j*integrate(first,1 if kind=='x' else sqrt(xi),z)+4*integrate(second,50,z)
        else:coefficients[i]=4j*integrate(general,70,z)
    indices=abs(np.arange(num_nodes)[:,None]-np.arange(num_nodes)[None,:])
    return coefficients[indices]

def A_x(xi,xi2,h_nodes,num_nodes):return _matrix('x',xi,xi2,h_nodes,num_nodes)
def A_z(xi,xi2,h_nodes,num_nodes):return _matrix('z',xi,xi2,h_nodes,num_nodes)
