#!/bin/bash

# Script généralisé pour concatener uniquement le code source d'un projet
# Usage: ./concat_code.sh [dossier_source] [fichier_sortie]

SOURCE_DIR=${1:-.}
OUTPUT_FILE=${2:-code_context.txt}
MAX_SIZE=1500000  # Limite en caractères

# Dossiers à ignorer complètement
IGNORE_DIRS=(
    "node_modules"
    ".git"
    ".vscode"
    ".idea"
    "dist"
    "build"
    "target"
    "vendor"
    "__pycache__"
    ".next"
    ".nuxt"
    "coverage"
    "temp"
    "tmp"
    ".cache"
    "logs"
    "uploads"
    "public/uploads"
    "storage"
    "bower_components"
    # Python
    "venv"
    "env"
    ".venv"
    ".env"
    "virtualenv"
    ".pytest_cache"
    ".mypy_cache"
    ".tox"
    "site-packages"
    # Java
    ".gradle"
    ".m2"
    ".mvn"
    "gradle"
    "maven-wrapper"
    "bin"
    "out"
    ".settings"
    ".project"
    ".classpath"
    ".factorypath"
    ".springBeans"
    ".sts4-cache"
    # React Native
    "android/app/build"
    "android/.gradle"
    "android/gradle"
    "android/gradlew"
    "android/gradlew.bat"
    "android/local.properties"
    "ios/build"
    "ios/Pods"
    "ios/Podfile.lock"
    "ios/*.xcworkspace"
    "ios/*.xcodeproj/xcuserdata"
    "ios/*.xcodeproj/project.xcworkspace"
    ".expo"
    ".expo-shared"
    "metro-cache"
    "react-native-logs"
    # Flutter (bonus)
    ".dart_tool"
    ".packages"
    "build/"
    ".flutter-plugins"
    ".flutter-plugins-dependencies"
)

# Fichiers à ignorer (patterns)
IGNORE_FILES=(
    "*.log"
    "*.tmp"
    "*.cache"
    "*.lock"
    "*.min.js"
    "*.min.css"
    "*.bundle.js"
    "*.chunk.js"
    ".DS_Store"
    "Thumbs.db"
    "*.pyc"
    "*.pyo"
    "*.class"
    "*.o"
    "*.so"
    "*.dll"
    "*.exe"
    "*.zip"
    "*.tar.gz"
    "*.rar"
    "*.7z"
    "*.pdf"
    "*.doc*"
    "*.xls*"
    "*.ppt*"
    "*.jpg"
    "*.jpeg"
    "*.png"
    "*.gif"
    "*.bmp"
    "*.svg"
    "*.ico"
    "*.mp3"
    "*.mp4"
    "*.avi"
    "*.mov"
    "*.wmv"
    "*.flv"
    # Python
    "*.egg-info"
    "*.egg"
    "*.whl"
    "*.pyd"
    "*.pdb"
    # Java
    "*.jar"
    "*.war"
    "*.ear"
    "*.nar"
    "*.iml"
    "*.ipr"
    "*.iws"
    # React Native/Mobile
    "*.apk"
    "*.ipa"
    "*.aab"
    "*.keystore"
    "*.jks"
    "*.p12"
    "*.mobileprovision"
    "gradlew"
    "gradlew.bat"
    "Podfile.lock"
    # Configuration files (optionnel - décommentez si vous voulez les ignorer)
    # "package-lock.json"
    # "yarn.lock"
    # "pnpm-lock.yaml"
    # "requirements.txt"
    # "Pipfile.lock"
    # "poetry.lock"
    # "pom.xml"
    # "build.gradle"
    # "Podfile"
)

# Extensions de code source uniquement
CODE_EXTENSIONS=(
    "*.js"
    "*.jsx"
    "*.ts"
    "*.tsx"
    "*.vue"
    "*.py"
    "*.java"
    "*.kt"
    "*.swift"
    "*.dart"
    "*.c"
    "*.cpp"
    "*.cc"
    "*.cxx"
    "*.h"
    "*.hpp"
    "*.cs"
    "*.php"
    "*.rb"
    "*.go"
    "*.rs"
    "*.scala"
    "*.r"
    "*.R"
    "*.m"
    "*.pl"
    "*.sh"
    "*.bash"
    "*.zsh"
    "*.fish"
    "*.ps1"
    "*.bat"
    "*.cmd"
    "*.sql"
    "*.html"
    "*.htm"
    "*.css"
    "*.scss"
    "*.sass"
    "*.less"
    "*.styl"
    "*.xml"
    "*.xsl"
    "*.xslt"
)

echo "🔧 Génération du contexte code source..."
echo "Source: $SOURCE_DIR"
echo "Sortie: $OUTPUT_FILE"
echo ""

# Construire la commande find pour ignorer les dossiers
FIND_IGNORE_DIRS=""
for dir in "${IGNORE_DIRS[@]}"; do
    FIND_IGNORE_DIRS="$FIND_IGNORE_DIRS -path '*/$dir' -prune -o"
done

# Construire la commande find pour les extensions
FIND_EXTENSIONS=""
for i in "${!CODE_EXTENSIONS[@]}"; do
    if [ $i -eq 0 ]; then
        FIND_EXTENSIONS="-name '${CODE_EXTENSIONS[$i]}'"
    else
        FIND_EXTENSIONS="$FIND_EXTENSIONS -o -name '${CODE_EXTENSIONS[$i]}'"
    fi
done

# Construire la commande find pour ignorer les fichiers
FIND_IGNORE_FILES=""
for file in "${IGNORE_FILES[@]}"; do
    FIND_IGNORE_FILES="$FIND_IGNORE_FILES ! -name '$file'"
done

# Initialiser le fichier de sortie
cat > "$OUTPUT_FILE" << EOF
# CONTEXTE CODE SOURCE - $(date)
# Répertoire: $SOURCE_DIR
# Contient uniquement le code source (pas de config/assets)

## STRUCTURE DU PROJET (fichiers de code uniquement)
EOF

# Générer la structure du projet
echo "\`\`\`" >> "$OUTPUT_FILE"
eval "find '$SOURCE_DIR' $FIND_IGNORE_DIRS \( $FIND_EXTENSIONS \) $FIND_IGNORE_FILES -print" | \
    sed "s|^$SOURCE_DIR/||" | sort >> "$OUTPUT_FILE"
echo "\`\`\`" >> "$OUTPUT_FILE"
echo "" >> "$OUTPUT_FILE"

# Fonction pour déterminer le langage
get_language() {
    case "${1##*.}" in
        js|jsx) echo "javascript" ;;
        ts|tsx) echo "typescript" ;;
        vue) echo "vue" ;;
        py) echo "python" ;;
        java) echo "java" ;;
        kt) echo "kotlin" ;;
        swift) echo "swift" ;;
        dart) echo "dart" ;;
        c|h) echo "c" ;;
        cpp|cc|cxx|hpp) echo "cpp" ;;
        cs) echo "csharp" ;;
        php) echo "php" ;;
        rb) echo "ruby" ;;
        go) echo "go" ;;
        rs) echo "rust" ;;
        scala) echo "scala" ;;
        r|R) echo "r" ;;
        m) echo "objective-c" ;;
        pl) echo "perl" ;;
        sh|bash|zsh|fish) echo "bash" ;;
        ps1) echo "powershell" ;;
        bat|cmd) echo "batch" ;;
        sql) echo "sql" ;;
        html|htm) echo "html" ;;
        css) echo "css" ;;
        scss) echo "scss" ;;
        sass) echo "sass" ;;
        less) echo "less" ;;
        xml|xsl|xslt) echo "xml" ;;
        *) echo "text" ;;
    esac
}

# Fonction pour ajouter un fichier
add_file() {
    local file="$1"
    local relative_path=$(realpath --relative-to="$SOURCE_DIR" "$file" 2>/dev/null || echo "$file")
    local size=$(wc -l < "$file" 2>/dev/null || echo "?")
    
    echo "## 📄 $relative_path" >> "$OUTPUT_FILE"
    echo "*Lignes: $size*" >> "$OUTPUT_FILE"
    echo "" >> "$OUTPUT_FILE"
    echo "\`\`\`$(get_language "$file")" >> "$OUTPUT_FILE"
    cat "$file" >> "$OUTPUT_FILE" 2>/dev/null
    echo "" >> "$OUTPUT_FILE"
    echo "\`\`\`" >> "$OUTPUT_FILE"
    echo "" >> "$OUTPUT_FILE"
    echo "---" >> "$OUTPUT_FILE"
    echo "" >> "$OUTPUT_FILE"
}

# Compter les fichiers trouvés
total_files=$(eval "find '$SOURCE_DIR' $FIND_IGNORE_DIRS \( $FIND_EXTENSIONS \) $FIND_IGNORE_FILES -print" | wc -l)
echo "📊 $total_files fichiers de code trouvés"

# Traiter les fichiers par ordre de priorité (plus petits d'abord pour éviter de dépasser la limite)
current_size=0
processed=0

eval "find '$SOURCE_DIR' $FIND_IGNORE_DIRS \( $FIND_EXTENSIONS \) $FIND_IGNORE_FILES -print" | \
    xargs wc -c 2>/dev/null | sort -n | while read size file; do
    
    # Ignorer la ligne de total de wc
    if [[ "$file" == "total" ]]; then
        continue
    fi
    
    # Vérifier la taille avant d'ajouter
    if [[ $current_size -lt $MAX_SIZE ]]; then
        add_file "$file"
        current_size=$(wc -c < "$OUTPUT_FILE")
        processed=$((processed + 1))
        
        echo "  ✓ $(realpath --relative-to="$SOURCE_DIR" "$file" 2>/dev/null || basename "$file") ($processed/$total_files)"
        
        # Mettre à jour la variable pour la prochaine itération
        if [[ $current_size -gt $MAX_SIZE ]]; then
            echo "⚠️  Limite de taille atteinte ($MAX_SIZE caractères)"
            break
        fi
    else
        echo "⚠️  Fichiers restants ignorés (limite de taille atteinte)"
        break
    fi
done

# Ajouter un résumé pour l'IA
cat >> "$OUTPUT_FILE" << EOF

## 🤖 RÉSUMÉ POUR L'IA

### Ce contexte contient:
- Structure complète du projet (arborescence des fichiers de code)
- Code source uniquement (pas de configuration, assets ou dépendances)
- Fichiers triés par taille pour optimiser l'utilisation de l'espace

### Instructions d'analyse:
1. Examinez d'abord la structure du projet
2. Identifiez les patterns architecturaux
3. Analysez les relations entre les modules
4. Focalisez sur la logique métier et les algorithmes

### Exclusions:
- Environnements virtuels Python (venv, env, .venv)
- Dossiers de build Java/Android (gradle, maven, target)
- Dossiers React Native (ios/build, android/build, Pods)
- Fichiers de configuration (.json, .env, etc.)
- Dépendances externes (node_modules, vendor, etc.)
- Assets (images, vidéos, documents)
- Fichiers compilés ou générés (.class, .jar, .apk, .ipa)
- Logs et fichiers temporaires

EOF

final_size=$(wc -c < "$OUTPUT_FILE")
final_lines=$(wc -l < "$OUTPUT_FILE")

echo ""
echo "✅ Contexte code généré avec succès!"
echo "📊 Statistiques:"
echo "   - Taille: $final_size caractères"
echo "   - Lignes: $final_lines"
echo "   - Fichiers traités: $processed/$total_files"
echo "📁 Fichier: $OUTPUT_FILE"
echo ""
echo "💡 Le fichier est prêt pour analyse IA - contient uniquement du code source!"