FROM php:8.5-fpm-trixie
RUN apt-get update && apt-get install -y --no-install-recommends nginx unzip curl && rm -rf /var/lib/apt/lists/* \
 && docker-php-ext-install pdo_mysql
COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
WORKDIR /app
COPY repo/laravel-php/ .
RUN composer install --no-dev --prefer-dist --optimize-autoloader --no-interaction && chown -R www-data:www-data storage bootstrap/cache
COPY docker/nginx.conf /etc/nginx/sites-enabled/default
COPY docker/fpm-pool.conf /usr/local/etc/php-fpm.d/zz-bench.conf
COPY docker/opcache.ini /usr/local/etc/php/conf.d/zz-opcache.ini
EXPOSE 8000
CMD ["sh","-c","php artisan config:cache && php artisan route:cache && php artisan migrate --force && php-fpm -D && exec nginx -g 'daemon off;'"]
