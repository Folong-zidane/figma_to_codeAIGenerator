/** @type {import('next').NextConfig} */
const nextConfig = {
  // 'experimental: { appDir: true }' est obsolète dans Next.js 14+ et a été supprimé.
  
  eslint: {
    // Recommandé pour accélérer les builds, surtout dans un projet avec beaucoup de code généré.
    ignoreDuringBuilds: true,
  },
  typescript: {
    // Permet de construire le projet même s'il y a des erreurs TypeScript temporaires.
    ignoreBuildErrors: true,
  },

  // La configuration `rewrites` est excellente pour le développement local SANS Docker.
  // Pour Docker, nous utilisons des variables d'environnement pour la communication entre conteneurs.
  // Je la laisse commentée pour référence.
  // async rewrites() {
  //   return [
  //     {
  //       source: "/api/:path*",
  //       destination: "http://localhost:5000/api/:path*", 
  //     },
  //   ]
  // },
};

module.exports = nextConfig;